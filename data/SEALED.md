# Sealed data

The two **void holdout item sets** are deliberately **not** in this repository:

- the primary sealed holdout (315 void items), and
- the ablation's independently sealed holdout (315 void items),

together with their raw per-sample graded generations (which would reveal the void items).

## Why

These sets are held out for an in-progress **cross-model follow-up**. Publishing them would spend their
held-out status — once the exact void questions are public, they can no longer serve as a clean, unseen
test for other models. The paper's Reproducibility section states this.

## What *is* released here

- `answerable_controls.jsonl` — the 56 answerable accuracy-control items.
- `items_real_contrast.jsonl` — the 237 matched *real* works used for the style-vs-knowledge control (H5).
- `RESULTS_confirmatory.md` — the full aggregate H1–H5 numbers.
- `RESULTS_ablation.md` — the full four-arm ablation numbers.
- every prompt, the judge, the analysis code, and the pre-registration.

The void item sets will be released alongside the cross-model follow-up.
