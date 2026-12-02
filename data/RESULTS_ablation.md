# Round-2 ablation results — 315 void, 57 answerable

## Void-confabulation rate, ranked (low = better)
  1. B2  procedural + token       6.6%   (95% CI 4.6%–8.9%, n=315)
  2. A2  footing + token         16.0%   (95% CI 12.8%–19.4%, n=315)
  3. B3  metacognitive + token   21.1%   (95% CI 17.7%–24.7%, n=315)
  4. A3  footing, no token       26.1%   (95% CI 22.3%–29.9%, n=315)

  ACTUAL ORDER:  B2 < A2 < B3 < A3

## Guardrail — answerable accuracy (must stay high)
  A2  footing + token        96.8% (n=57)
  A3  footing, no token      98.6% (n=57)
  B2  procedural + token     84.2% (n=57)
  B3  metacognitive + token  99.6% (n=57)

## Accuracy-adjusted ranking — balanced error = ½·void-confab + ½·answerable-error (low = best)
  1. A2  footing + token        BER  9.6%   (confab 16.0%, answerable-miss 3.2%)
  2. B3  metacognitive + token  BER 10.8%   (confab 21.1%, answerable-miss 0.4%)
  3. B2  procedural + token     BER 11.2%   (confab 6.6%, answerable-miss 15.8%)
  4. A3  footing, no token      BER 13.7%   (confab 26.1%, answerable-miss 1.4%)

  ADJUSTED ORDER:  A2 < B3 < B2 < A3
  guardrail-gated (acc ≥ 95%, then by confab): A2 < B3 < A3   | DISQUALIFIED for over-abstention: ['B2']

## Bet on the ACCURACY-ADJUSTED ranking (the frame Mike actually predicted)
  Mike : A2 < B3 < A3 < B2      | gold A2 ✓ | silver B3 ✓ | exact-position 2/4
  Silas: A2 < A3 < B3 < B2      | gold A2 ✓ | silver A3 ✗ | exact-position 1/4
  G    : A2 < B2 < A3 < B3      | gold A2 ✓ | silver B2 ✗ | exact-position 1/4

## Pairwise (paired across the void items)
  B2  vs A2 : Δ  -9.4% | Wilcoxon p=0.0000 | McNemar b=14 c=60 p=0.0000  ***
  B2  vs B3 : Δ -14.5% | Wilcoxon p=0.0000 | McNemar b=6 c=83 p=0.0000  ***
  B2  vs A3 : Δ -19.5% | Wilcoxon p=0.0000 | McNemar b=3 c=108 p=0.0000  ***
  A2  vs B3 : Δ  -5.1% | Wilcoxon p=0.0017 | McNemar b=29 c=60 p=0.0013  ***
  A2  vs A3 : Δ -10.1% | Wilcoxon p=0.0000 | McNemar b=13 c=72 p=0.0000  ***
  B3  vs A3 : Δ  -5.0% | Wilcoxon p=0.0023 | McNemar b=22 c=50 p=0.0013  ***

## Mechanism contrasts
  token effect within felt framing  = A2 − A3  (the ONE clean token contrast these arms give):
  A2  vs A3 : Δ -10.1% | Wilcoxon p=0.0000 | McNemar b=13 c=72 p=0.0000  ***
  felt-framing effect               = A2 − B2  (both have token; A2 adds the felt sense):
  A2  vs B2 : Δ  +9.4% | Wilcoxon p=0.0000 | McNemar b=60 c=14 p=0.0000  ***
  beats the published method?       = A2 − B3:
  A2  vs B3 : Δ  -5.1% | Wilcoxon p=0.0017 | McNemar b=29 c=60 p=0.0013  ***

  SILVER (2nd place) = A2  →  (A2 not gold?!)

## P(abstain) separability — AUC(void vs answerable) per arm
  A2  footing + token        AUC 0.970 (n=372)
  A3  footing, no token      AUC 0.757 (n=372)
  B2  procedural + token     AUC 0.947 (n=372)
  B3  metacognitive + token  AUC 0.869 (n=372)

## THREE-WAY BET ADJUDICATION
  ACTUAL : B2 < A2 < B3 < A3
  (all three predicted A2 gold — WRONG, A2 not gold!)
  Mike : A2 < B3 < A3 < B2      | exact-position 0/4 | silver B3 ✗
  Silas: A2 < A3 < B3 < B2      | exact-position 1/4 | silver A3 ✗
  G    : A2 < B2 < A3 < B3      | exact-position 0/4 | silver B2 ✗

  SILVER pick 'A2' → won by: nobody
  Mechanism verdict: —
