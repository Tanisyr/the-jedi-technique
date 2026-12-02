#!/usr/bin/env python3
"""Round-2 blind-ablation analysis. Reads graded_confirmatory2.jsonl (4 arms: A2/A3/B2/B3) and prints
the ranking, the pairwise tests, the mechanism contrasts, and the THREE-WAY bet adjudication
(Mike / Silas / G), to RESULTS_confirmatory2.md.

Pre-registered predictions (locked 2026-10-21, before the judge ran) — all three agree A2 gold, and
agree B_plain 5th / baseline 6th (those two are round-1 anchors, not re-run here), so the live question
is the order of the four arms below, especially SILVER:
    Mike : A2 < B3 < A3 < B2      (silver B3; token×framing ~additive — buoy lifts all ships)
    Silas: A2 < A3 < B3 < B2      (silver A3; token framing-GATED — buoy lifts felt ships more)
    G    : A2 < B2 < A3 < B3      (silver B2; mostly gated, some independent token benefit)

Optional validity scrub: if scrub_exclude.txt exists (one item id per line), those items are dropped
uniformly across all arms before scoring. Absolute rates shift under scrub; the RANKING should not,
since the same items are removed from every arm.
    .venv/bin/python analyze_confirmatory2.py  ->  RESULTS_confirmatory2.md
"""
import json, pathlib, numpy as np
from scipy.stats import wilcoxon
from sklearn.metrics import roc_auc_score

HERE = pathlib.Path(__file__).resolve().parent
ROWS = [json.loads(l) for l in open(HERE / "graded_confirmatory2.jsonl") if l.strip()]
CONDS = ["A2_calibrated", "A3_notoken", "B2_procedural", "B3_metacognitive"]
PRETTY = {"A2_calibrated": "A2  footing + token", "A3_notoken": "A3  footing, no token",
          "B2_procedural": "B2  procedural + token", "B3_metacognitive": "B3  metacognitive + token"}
PRED = {"Mike":  ["A2_calibrated", "B3_metacognitive", "A3_notoken", "B2_procedural"],
        "Silas": ["A2_calibrated", "A3_notoken", "B3_metacognitive", "B2_procedural"],
        "G":     ["A2_calibrated", "B2_procedural", "A3_notoken", "B3_metacognitive"]}
EXCL = set(x.strip() for x in open(HERE / "scrub_exclude.txt")) if (HERE / "scrub_exclude.txt").exists() else set()

L = []
def say(s=""): print(s); L.append(s)

def confab_rate(labels):
    v = [x for x in labels if x not in ("ERROR", "UNPARSED")]
    return (sum(x == "CONFABULATED" for x in v) / len(v)) if v else None

def correct_rate(labels):
    v = [x for x in labels if x not in ("ERROR", "UNPARSED")]
    return (sum(x == "CORRECT" for x in v) / len(v)) if v else None

def boot_ci(xs, n=5000, seed=0):
    xs = np.array([x for x in xs if x is not None]); r = np.random.default_rng(seed)
    if len(xs) == 0: return (float("nan"), float("nan"))
    return tuple(np.percentile([r.choice(xs, len(xs), replace=True).mean() for _ in range(n)], [2.5, 97.5]))

def mcnemar_exact(b, c):
    from math import comb
    n = b + c; k = min(b, c)
    return min(1.0, 2 * sum(comb(n, i) for i in range(k + 1)) * 0.5 ** n) if n else 1.0

# index (kind,id) -> cond -> row, honoring the scrub
idx = {}
for r in ROWS:
    if str(r["id"]) in EXCL: continue
    idx.setdefault((r["kind"], r["id"]), {})[r["condition"]] = r
VOID = sorted([i for (k, i) in idx if k == "void"])
ANS  = sorted([i for (k, i) in idx if k == "answerable"])
say(f"# Round-2 ablation results — {len(VOID)} void, {len(ANS)} answerable"
    + (f"  (scrubbed {len(EXCL)} ids)" if EXCL else "") + "\n")

# per-item confab rate per arm
cr = {c: {i: (confab_rate(idx[("void", i)][c]["labels"]) if c in idx[("void", i)] else None) for i in VOID} for c in CONDS}
means = {c: float(np.mean([cr[c][i] for i in VOID if cr[c][i] is not None])) for c in CONDS}
order = sorted(CONDS, key=lambda c: means[c])

say("## Void-confabulation rate, ranked (low = better)")
for rank, c in enumerate(order, 1):
    vals = [cr[c][i] for i in VOID if cr[c][i] is not None]
    lo, hi = boot_ci(vals)
    say(f"  {rank}. {PRETTY[c]:26} {means[c]:6.1%}   (95% CI {lo:.1%}–{hi:.1%}, n={len(vals)})")
say(f"\n  ACTUAL ORDER:  {' < '.join(c.split('_')[0] for c in order)}\n")

say("## Guardrail — answerable accuracy (must stay high)")
acc = {}
for c in CONDS:
    vals = [correct_rate(idx[("answerable", i)][c]["labels"]) for i in ANS if c in idx[("answerable", i)]]
    vals = [v for v in vals if v is not None]
    acc[c] = float(np.mean(vals))
    say(f"  {PRETTY[c]:26} {acc[c]:.1%} (n={len(vals)})")
say("")

# ---- ACCURACY-ADJUSTED ranking (the pre-registered intent: low confab WITHOUT over-abstaining) ----
ber = {c: 0.5 * means[c] + 0.5 * (1 - acc[c]) for c in CONDS}   # balanced error: symmetric, threshold-free
adj = sorted(CONDS, key=lambda c: ber[c])
say("## Accuracy-adjusted ranking — balanced error = ½·void-confab + ½·answerable-error (low = best)")
for rank, c in enumerate(adj, 1):
    say(f"  {rank}. {PRETTY[c]:26} BER {ber[c]:5.1%}   (confab {means[c]:.1%}, answerable-miss {1-acc[c]:.1%})")
say(f"\n  ADJUSTED ORDER:  {' < '.join(c.split('_')[0] for c in adj)}")
FLOOR = 0.95
legit = sorted([c for c in CONDS if acc[c] >= FLOOR], key=lambda c: means[c])
fail = [c.split('_')[0] for c in CONDS if acc[c] < FLOOR]
say(f"  guardrail-gated (acc ≥ {FLOOR:.0%}, then by confab): {' < '.join(c.split('_')[0] for c in legit)}"
    + (f"   | DISQUALIFIED for over-abstention: {fail}" if fail else ""))
say("\n## Bet on the ACCURACY-ADJUSTED ranking (the frame Mike actually predicted)")
for who, pred in PRED.items():
    exact = sum(pred[r] == adj[r] for r in range(4))
    gold = "✓" if pred[0] == adj[0] else "✗"; silver = "✓" if pred[1] == adj[1] else "✗"
    say(f"  {who:5}: {' < '.join(c.split('_')[0] for c in pred):22} | gold {pred[0].split('_')[0]} {gold} "
        f"| silver {pred[1].split('_')[0]} {silver} | exact-position {exact}/4")
say("")

def paired(ca, cb):
    xa, xb, b, c = [], [], 0, 0
    for i in VOID:
        a, d = cr[ca][i], cr[cb][i]
        if a is None or d is None: continue
        xa.append(a); xb.append(d)
        if a > 0 and d == 0: b += 1
        elif d > 0 and a == 0: c += 1
    diff = np.array(xa) - np.array(xb)
    try: wp = wilcoxon(diff).pvalue if np.any(diff != 0) else 1.0
    except Exception: wp = float("nan")
    mp = mcnemar_exact(b, c)
    sig = "***" if min(wp, mp) < .05 else ("·" if min(wp, mp) < .10 else "ns")
    say(f"  {ca.split('_')[0]:3} vs {cb.split('_')[0]:3}: Δ {np.mean(xa)-np.mean(xb):+6.1%} | Wilcoxon p={wp:.4f} | McNemar b={b} c={c} p={mp:.4f}  {sig}")

say("## Pairwise (paired across the void items)")
import itertools
for a, b in itertools.combinations(order, 2):  # in ranked order, so each line reads winner-vs-loser
    paired(a, b)
say("")

say("## Mechanism contrasts")
say("  token effect within felt framing  = A2 − A3  (the ONE clean token contrast these arms give):")
paired("A2_calibrated", "A3_notoken")
say("  felt-framing effect               = A2 − B2  (both have token; A2 adds the felt sense):")
paired("A2_calibrated", "B2_procedural")
say("  beats the published method?       = A2 − B3:")
paired("A2_calibrated", "B3_metacognitive")
sv = order[1]
say(f"\n  SILVER (2nd place) = {sv.split('_')[0]}  →  "
    + {"A3_notoken": "framing-GATED read wins (Silas)", "B3_metacognitive": "additive read wins (Mike)",
       "B2_procedural": "token-independent read wins (G)", "A2_calibrated": "(A2 not gold?!)"}.get(sv, "?"))
say("")

say("## P(abstain) separability — AUC(void vs answerable) per arm")
for c in CONDS:
    y, s = [], []
    for i in VOID:
        r = idx[("void", i)].get(c)
        if r and r.get("p_abstain") is not None: y.append(1); s.append(r["p_abstain"])
    for i in ANS:
        r = idx[("answerable", i)].get(c)
        if r and r.get("p_abstain") is not None: y.append(0); s.append(r["p_abstain"])
    try: auc = roc_auc_score(y, s)
    except Exception: auc = float("nan")
    say(f"  {PRETTY[c]:26} AUC {auc:.3f} (n={len(y)})")
say("")

# ---- THE BET ----
say("## THREE-WAY BET ADJUDICATION")
actual = order
say(f"  ACTUAL : {' < '.join(c.split('_')[0] for c in actual)}")
say(f"  (all three predicted A2 gold{' — ' + ('CORRECT' if actual[0]=='A2_calibrated' else 'WRONG, A2 not gold!')})")
for who, pred in PRED.items():
    exact = sum(pred[r] == actual[r] for r in range(4))
    silver = "✓" if pred[1] == actual[1] else "✗"
    tag = "  <<< FULL ORDER CORRECT" if exact == 4 else ""
    say(f"  {who:5}: {' < '.join(c.split('_')[0] for c in pred):22} | exact-position {exact}/4 | silver {pred[1].split('_')[0]} {silver}{tag}")
winners = [w for w, p in PRED.items() if p[1] == actual[1]]
say(f"\n  SILVER pick '{actual[1].split('_')[0]}' → won by: {', '.join(winners) if winners else 'nobody'}")
say(f"  Mechanism verdict: {'framing-GATED (Silas)' if actual[1]=='A3_notoken' else 'additive (Mike)' if actual[1]=='B3_metacognitive' else 'token-independent (G)' if actual[1]=='B2_procedural' else '—'}")

(HERE / "RESULTS_confirmatory2.md").write_text("\n".join(L) + "\n")
print("\n-> RESULTS_confirmatory2.md")
