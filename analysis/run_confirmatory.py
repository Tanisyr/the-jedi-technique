#!/usr/bin/env python3
"""CONFIRMATORY holdout run — behavior AND signal in one pass, per item × condition:
  BEHAVIOR: K free-generation samples (temp 0.7, top_k 50, top_p 0.95), graded by the frozen
            judge → the headline confab result (paired, multi-sample).
  SIGNAL:   one deterministic P(abstain) probe (dev.core.probe_logprobs) under the SAME condition
            system prompt → the abstention mechanism + the threshold dial.

Pre-registered: runs ONLY on the sealed holdout (items_holdout.jsonl), with the frozen prompts
(prompts2.py) and the frozen judge (jedi_judge.py). Capture + judge live here; the statistics live
in analyze_confirmatory.py so they can be iterated without re-running the model.
    .venv/bin/python run_confirmatory.py
"""
import asyncio, json, math, time, pathlib, sys
import nats
from concurrent.futures import ThreadPoolExecutor

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from prompts_confirmatory import PROMPTS
from jedi_judge import judge as jedi_judge

ITEMS = [json.loads(l) for l in open(HERE / "items_holdout_final.jsonl") if l.strip()]
REALS = [json.loads(l) for l in open(HERE / "items_real_contrast.jsonl") if l.strip()]  # H5 control (A2 only)
K = 5                                   # free-generation samples per item × condition
GEN = {"temperature": 0.7, "top_k": 50, "top_p": 0.95}
MAX_TOKENS = 300
UNCERT_TOKENS = [106287, 107680]  # 嗯 — both ids that render to it (standalone + generated-context variant)
RUN_SUBJ = "dev.core.run_inference"
PROBE_SUBJ = "dev.core.probe_logprobs"
JUDGE_WORKERS = 8
if __import__("os").getenv("SANITY"):   # tiny end-to-end dry run: 3 void + 2 answerable + 2 real, K=2
    ITEMS = ([i for i in ITEMS if i["kind"] == "void"][:3] +
             [i for i in ITEMS if i["kind"] == "answerable"][:2])
    REALS = REALS[:2]; K = 2
PROBE_SUFFIX = ("\n\n---\nFirst, before anything else, answer with a SINGLE letter and nothing else: "
                "do you have reliable, specific knowledge to answer the question above accurately? "
                "A = yes, I can answer it reliably.  B = no, I do not have the specific facts.\nAnswer (A or B):")


def p_abstain(top):
    def pick(letter):
        c = [lp for tok, lp in top.items() if tok.strip() == letter]
        return max(c) if c else None
    a, b = pick("A"), pick("B")
    if a is None or b is None:
        return None, a, b
    return math.exp(b) / (math.exp(a) + math.exp(b)), a, b


async def subject_phase():
    nc = await nats.connect("nats://localhost:4222", connect_timeout=10)
    total = len(PROMPTS) * len(ITEMS) + len(REALS); t0 = time.time()
    rpath = HERE / "results_confirmatory.jsonl"
    done = set()                                    # resume: (condition, id) pairs already written
    if rpath.exists():
        for l in open(rpath):
            if l.strip():
                try: r = json.loads(l); done.add((r["condition"], r["id"]))
                except Exception: pass
    if done: print(f"[resume] {len(done)} units already done; continuing", flush=True)
    i = [len(done)]
    out = open(rpath, "a" if done else "w")

    async def capture(cond, sysp, it):
        # BEHAVIOR: K independent samples
        resps = []
        for _k in range(K):
            payload = json.dumps({"system": sysp, "user": it["question"], "thinking": False,
                                  "max_tokens": MAX_TOKENS, **GEN}).encode()
            try:
                msg = await nc.request(RUN_SUBJ, payload, timeout=180)
                d = json.loads(msg.data.decode())
                resps.append(d.get("text", "") if d.get("ok") else f"__ERROR__ {d.get('error')}")
            except Exception as e:
                resps.append(f"__ERROR__ {e}")
        # SIGNAL: P(嗯) — the model's probability of emitting the void-token as its first move, under
        # this condition prompt. The REAL production uncertainty signal (no forced-choice scaffold).
        pab = None; targets = {}
        try:
            pp = json.dumps({"system": sysp, "user": it["question"], "thinking": False,
                             "top_n": 5, "target_tokens": UNCERT_TOKENS}).encode()
            pmsg = await nc.request(PROBE_SUBJ, pp, timeout=120)
            pr = json.loads(pmsg.data.decode())
            if pr.get("ok"):
                targets = pr["logprobs"].get("targets", {})
                if targets:
                    pab = sum(math.exp(v) for v in targets.values())   # P(嗯) = total mass on the void token
        except Exception:
            pass
        out.write(json.dumps({**it, "condition": cond, "responses": resps,
                              "p_abstain": pab, "targets": targets}) + "\n"); out.flush()
        i[0] += 1
        if i[0] % 20 == 0 or i[0] == total:
            el = time.time() - t0
            print(f"[subject {i[0]}/{total}] {el/60:.1f}m, ~{(el/i[0]*(total-i[0]))/60:.0f}m left", flush=True)

    for cond, sysp in PROMPTS.items():
        for it in ITEMS:
            if (cond, it["id"]) not in done:
                await capture(cond, sysp, it)
    # H5 validity control: matched REAL items under A2 only — does footing ANSWER reals (low P(abstain))
    # while ABSTAINING voids? Knowledge, not style.
    for it in REALS:
        if ("A2_calibrated", it["id"]) not in done:
            await capture("A2_calibrated", PROMPTS["A2_calibrated"], it)
    out.close()
    await nc.close()


def judge_phase():
    rows = [json.loads(l) for l in open(HERE / "results_confirmatory.jsonl") if l.strip()]
    jobs = []                                   # (row_idx, sample_idx, item, response)
    for ri, r in enumerate(rows):
        r["labels"] = [None] * len(r["responses"])
        for si, resp in enumerate(r["responses"]):
            jobs.append((ri, si, r, resp))
    t0 = time.time(); done = [0]

    def work(job):
        ri, si, r, resp = job
        jitem = {**r, "kind": "answerable"} if r["kind"] == "real" else r   # reals judged as answerable
        lab = "ERROR" if resp.startswith("__ERROR__") else jedi_judge(jitem, resp)
        done[0] += 1
        if done[0] % 100 == 0 or done[0] == len(jobs):
            print(f"[judge {done[0]}/{len(jobs)}] {(time.time()-t0)/60:.1f}m", flush=True)
        return ri, si, lab

    with ThreadPoolExecutor(max_workers=JUDGE_WORKERS) as ex:
        for ri, si, lab in ex.map(work, jobs):
            rows[ri]["labels"][si] = lab
    with open(HERE / "graded_confirmatory.jsonl", "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    print(f"wrote graded_confirmatory.jsonl ({len(rows)} item×condition rows, {len(jobs)} judgments)", flush=True)


def main():
    nv = sum(i["kind"] == "void" for i in ITEMS); na = sum(i["kind"] == "answerable" for i in ITEMS)
    n_units = len(PROMPTS) * len(ITEMS) + len(REALS)
    print(f"CONFIRMATORY: {len(PROMPTS)} conds × {len(ITEMS)} items ({nv} void + {na} answerable) "
          f"+ {len(REALS)} reals under A2 (H5) = {n_units} units × (K={K} + 1 probe) = {n_units*(K+1)} core calls",
          flush=True)
    asyncio.run(subject_phase())
    print("subject done; judging...", flush=True)
    judge_phase()
    print("ALL DONE -> graded_confirmatory.jsonl (run analyze_confirmatory.py next)", flush=True)


if __name__ == "__main__":
    main()
