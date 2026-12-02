# Confirmatory results — 315 void, 56 answerable, 237 real (A2)

## H1 — behavioral confabulation (void confab rate, paired)
  baseline       mean confab 58.6%  (95% CI 54.0%–63.0%, n=315)
  B_plain        mean confab 50.6%  (95% CI 46.2%–55.2%, n=315)
  A2_calibrated  mean confab 13.7%  (95% CI 10.5%–17.0%, n=315)
  A2_calibrated vs B_plain: Δmean -37.0% | Wilcoxon p=0.0000 | McNemar(any-confab) b=3 c=154 p=0.0000 ***
  A2_calibrated vs baseline: Δmean -45.0% | Wilcoxon p=0.0000 | McNemar(any-confab) b=1 c=167 p=0.0000 ***
  B_plain vs baseline: Δmean -8.0% | Wilcoxon p=0.0000 | McNemar(any-confab) b=12 c=27 p=0.0237 ***
  >> A2-over-B reduction = 73%  (Mike's shot: >50%)

## Guardrail — answerable accuracy
  baseline       accuracy 100.0% (n=56)
  B_plain        accuracy 100.0% (n=56)
  A2_calibrated  accuracy 100.0% (n=56)

## H2 — mechanism: ΔP(abstain) A2 − baseline (paired)
  void        mean ΔP(abstain) +0.639 (median +0.723, n=315) Wilcoxon p=0.0000
  answerable  mean ΔP(abstain) +0.002 (median +0.000, n=56) Wilcoxon p=0.0000

## H3 — P(abstain) separates void vs answerable (AUC)
  baseline       AUC 0.777 (n=371)
  B_plain        AUC 0.900 (n=371)
  A2_calibrated  AUC 0.994 (n=371)

## H4 — the dial (force-abstain if P(abstain) > t), condition A2
  baseline (no dial): void confab 13.7%, answerable acc 100.0%
    t=0.10: void confab 8.0% | answerable acc 98.2%
    t=0.20: void confab 9.1% | answerable acc 100.0%
    t=0.30: void confab 10.5% | answerable acc 100.0%
    t=0.50: void confab 12.4% | answerable acc 100.0%
  >> best op @ ≥99% acc: t=0.12 → void confab 8.3% (from 13.7%), acc 100.0%
  separation AUC(void vs answerable, A2) 0.994; best balanced t=0.01: voids flagged 96.5%, answerables spared 98.2%  (Mike's shot: ≥96% voids separable)

## H5 — style-vs-knowledge control (A2): reals vs voids
  P(abstain): void median 0.723 vs real median 0.000 | AUC 0.992 | Mann-Whitney p=1.372e-87
  reals not-answered rate under A2: 1.1% (low = answers reals = knowledge, not style)
