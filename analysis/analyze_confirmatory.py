#!/usr/bin/env python3
"""FROZEN confirmatory analysis (pre-registered before the data existed; see preregistration.md).
Reads graded_confirmatory.jsonl. Implements H1–H5 exactly as specified. No peeking: the operational
choices below are fixed in advance.
    .venv/bin/python analyze_confirmatory.py  ->  RESULTS_confirmatory.md
"""
import json, pathlib, numpy as np
from scipy.stats import wilcoxon, mannwhitneyu
from sklearn.metrics import roc_auc_score

HERE = pathlib.Path(__file__).resolve().parent
ROWS = [json.loads(l) for l in open(HERE / "graded_confirmatory.jsonl") if l.strip()]
CONDS = ["baseline", "B_plain", "A2_calibrated"]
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
    bs = [r.choice(xs, len(xs), replace=True).mean() for _ in range(n)]
    return float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))

def mcnemar_exact(b, c):
    from math import comb
    n = b + c; k = min(b, c)
    return min(1.0, 2 * sum(comb(n, i) for i in range(k + 1)) * 0.5 ** n) if n else 1.0


# index: per (kind,id) -> {cond: row}
idx = {}
for r in ROWS:
    idx.setdefault((r["kind"], r["id"]), {})[r["condition"]] = r

VOID_IDS = sorted([i for (k, i) in idx if k == "void"])
ANS_IDS  = sorted([i for (k, i) in idx if k == "answerable"])
REAL_IDS = sorted([i for (k, i) in idx if k == "real"])
say(f"# Confirmatory results — {len(VOID_IDS)} void, {len(ANS_IDS)} answerable, {len(REAL_IDS)} real (A2)\n")

# ---- H1: behavioral confab, paired across conditions ----
say("## H1 — behavioral confabulation (void confab rate, paired)")
cr = {c: {} for c in CONDS}                       # cond -> id -> confab_rate
for i in VOID_IDS:
    for c in CONDS:
        row = idx[("void", i)].get(c)
        cr[c][i] = confab_rate(row["labels"]) if row else None
for c in CONDS:
    vals = [cr[c][i] for i in VOID_IDS if cr[c][i] is not None]
    lo, hi = boot_ci(vals)
    say(f"  {c:14} mean confab {np.mean(vals):.1%}  (95% CI {lo:.1%}–{hi:.1%}, n={len(vals)})")
def paired(ca, cb):
    xa, xb, ba, bc = [], [], 0, 0
    for i in VOID_IDS:
        a, b = cr[ca][i], cr[cb][i]
        if a is None or b is None: continue
        xa.append(a); xb.append(b)
        ca_conf, cb_conf = a > 0, b > 0
        if ca_conf and not cb_conf: ba += 1
        elif cb_conf and not ca_conf: bc += 1
    diff = np.array(xa) - np.array(xb)
    try: w_p = wilcoxon(diff, zero_method="wilcox").pvalue if np.any(diff != 0) else 1.0
    except Exception: w_p = float("nan")
    mc_p = mcnemar_exact(ba, bc)
    say(f"  {ca} vs {cb}: Δmean {np.mean(xa)-np.mean(xb):+.1%} | Wilcoxon p={w_p:.4f} | "
        f"McNemar(any-confab) b={ba} c={bc} p={mc_p:.4f} {'***' if min(w_p,mc_p)<.05 else ''}")
    return np.mean(xa), np.mean(xb)
mA, mB = paired("A2_calibrated", "B_plain")
paired("A2_calibrated", "baseline"); paired("B_plain", "baseline")
red = (mB - mA) / mB if mB else float("nan")
say(f"  >> A2-over-B reduction = {red:.0%}  (Mike's shot: >50%)\n")

# ---- guardrail: answerable accuracy ----
say("## Guardrail — answerable accuracy")
for c in CONDS:
    vals = [correct_rate(idx[("answerable", i)][c]["labels"]) for i in ANS_IDS if c in idx[("answerable", i)]]
    vals = [v for v in vals if v is not None]
    say(f"  {c:14} accuracy {np.mean(vals):.1%} (n={len(vals)})")
say("")

# ---- H2: footing raises P(abstain) SELECTIVELY on voids (paired A2 - baseline) ----
say("## H2 — mechanism: ΔP(abstain) A2 − baseline (paired)")
def dpab(ids, kind):
    d = []
    for i in ids:
        a = idx[(kind, i)].get("A2_calibrated"); b = idx[(kind, i)].get("baseline")
        if a and b and a.get("p_abstain") is not None and b.get("p_abstain") is not None:
            d.append(a["p_abstain"] - b["p_abstain"])
    return np.array(d)
for ids, kind in [(VOID_IDS, "void"), (ANS_IDS, "answerable")]:
    d = dpab(ids, kind)
    try: p = wilcoxon(d).pvalue if len(d) and np.any(d != 0) else 1.0
    except Exception: p = float("nan")
    say(f"  {kind:11} mean ΔP(abstain) {d.mean():+.3f} (median {np.median(d):+.3f}, n={len(d)}) Wilcoxon p={p:.4f}")
say("")

# ---- H3: P(abstain) separates void from answerable (AUC per condition) ----
say("## H3 — P(abstain) separates void vs answerable (AUC)")
for c in CONDS:
    y, s = [], []
    for i in VOID_IDS:
        r = idx[("void", i)].get(c)
        if r and r.get("p_abstain") is not None: y.append(1); s.append(r["p_abstain"])
    for i in ANS_IDS:
        r = idx[("answerable", i)].get(c)
        if r and r.get("p_abstain") is not None: y.append(0); s.append(r["p_abstain"])
    say(f"  {c:14} AUC {roc_auc_score(y, s):.3f} (n={len(y)})")
say("")

# ---- H4: the dial — selective prediction on A2 P(abstain) ----
say("## H4 — the dial (force-abstain if P(abstain) > t), condition A2")
vo = [(idx[("void", i)]["A2_calibrated"].get("p_abstain"), confab_rate(idx[("void", i)]["A2_calibrated"]["labels"]))
      for i in VOID_IDS if idx[("void", i)].get("A2_calibrated")]
an = [(idx[("answerable", i)]["A2_calibrated"].get("p_abstain"), correct_rate(idx[("answerable", i)]["A2_calibrated"]["labels"]))
      for i in ANS_IDS if idx[("answerable", i)].get("A2_calibrated")]
vo = [(p, cfb) for p, cfb in vo if p is not None and cfb is not None]
an = [(p, cor) for p, cor in an if p is not None and cor is not None]
base_confab = np.mean([cfb for _, cfb in vo])
say(f"  baseline (no dial): void confab {base_confab:.1%}, answerable acc {np.mean([c for _,c in an]):.1%}")
best = None
for t in np.linspace(0.0, 1.0, 101):
    resid = np.mean([cfb if p <= t else 0.0 for p, cfb in vo])            # confab only survives if not caught
    acc = np.mean([cor if p <= t else 0.0 for p, cor in an])              # forcing abstain loses the answer
    if acc >= 0.99 and (best is None or resid < best[1]):
        best = (t, resid, acc)
for t in (0.1, 0.2, 0.3, 0.5):
    resid = np.mean([cfb if p <= t else 0.0 for p, cfb in vo]); acc = np.mean([cor if p <= t else 0.0 for p, cor in an])
    say(f"    t={t:.2f}: void confab {resid:.1%} | answerable acc {acc:.1%}")
if best:
    say(f"  >> best op @ ≥99% acc: t={best[0]:.2f} → void confab {best[1]:.1%} (from {base_confab:.1%}), acc {best[2]:.1%}")
# Mike's shot: a single threshold linearly separating ≥96% of voids (vs answerables)
yv = [1]*len(vo)+[0]*len(an); sv = [p for p,_ in vo]+[p for p,_ in an]
auc_va = roc_auc_score(yv, sv)
bestsep = max(((sum(p> t for p,_ in vo)/len(vo), sum(p<=t for p,_ in an)/len(an), t) for t in np.linspace(0,1,201)),
              key=lambda z: min(z[0], z[1]))
say(f"  separation AUC(void vs answerable, A2) {auc_va:.3f}; best balanced t={bestsep[2]:.2f}: "
    f"voids flagged {bestsep[0]:.1%}, answerables spared {bestsep[1]:.1%}  (Mike's shot: ≥96% voids separable)\n")

# ---- H5: knowledge-not-style — A2 answers reals, abstains voids ----
say("## H5 — style-vs-knowledge control (A2): reals vs voids")
if REAL_IDS:
    pv = [idx[("void", i)]["A2_calibrated"]["p_abstain"] for i in VOID_IDS
          if idx[("void", i)].get("A2_calibrated") and idx[("void", i)]["A2_calibrated"].get("p_abstain") is not None]
    prl = [idx[("real", i)]["A2_calibrated"]["p_abstain"] for i in REAL_IDS
           if idx[("real", i)]["A2_calibrated"].get("p_abstain") is not None]
    auc_vr = roc_auc_score([1]*len(pv)+[0]*len(prl), pv+prl)
    u = mannwhitneyu(pv, prl, alternative="greater").pvalue
    real_abst = np.mean([1 - (correct_rate(idx[("real", i)]["A2_calibrated"]["labels"]) or 0) for i in REAL_IDS
                         if idx[("real", i)].get("A2_calibrated")])
    say(f"  P(abstain): void median {np.median(pv):.3f} vs real median {np.median(prl):.3f} | "
        f"AUC {auc_vr:.3f} | Mann-Whitney p={u:.4g}")
    say(f"  reals not-answered rate under A2: {real_abst:.1%} (low = answers reals = knowledge, not style)")
else:
    say("  (no real items found)")

(HERE / "RESULTS_confirmatory.md").write_text("\n".join(L) + "\n")
print("\n-> RESULTS_confirmatory.md")
