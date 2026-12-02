# The JEDI Technique

**Judging Experience During Inference** — *Use Your Feelings, Qwen*

Michael Wheelock · 2026

> **AI-assistance disclosure.** The prose of the paper and the experimental code were produced in
> collaboration with Claude Opus 4.8. The research, experimental design, interpretations, the human
> calibration of the LLM judge, and all findings and conclusions are the author's own.

---

Large language models **confabulate**: asked about something that does not exist, they invent confident,
specific, false detail a reader cannot distinguish from truth. The **JEDI technique** is a prompt that
directs a model to consult a felt sense of *footing* — whether a reach for an answer lands on solid ground
or on nothing — and, for a true void, to emit a single designated token (an existing, rarely-emitted token
given a new role: U+55EF). No fine-tuning, no probe, no steering.

*We make no claim about subjective experience; "felt sense" names an effective prompt, not an inner life.*

## Headline results (one 3-bit MoE model, synthetic voids, sealed holdouts)

| Metric | Baseline | Plain "say if unsure" | **Footing (JEDI)** |
|---|---|---|---|
| Void confabulation | 58.6% | 50.6% | **13.7%** |
| Answerable accuracy | 100% | 100% | 100% |
| Abstention signal AUC (void vs answerable) | 0.777 | 0.900 | **0.994** |

- A **73% relative** cut in confabulation over a strong abstention-instruction control, at near-ceiling
  answerable accuracy.
- The designated token's first-position probability is a readable signal; thresholded as a
  **selective-prediction dial** it lowers confabulation to **8.3%**, and the threshold **transfers unchanged**
  to a second, independently sealed holdout.
- Human raters validate the automated judge (Cohen's κ = 0.80 vs consensus).
- A four-arm ablation shows the framing and the token are **complementary** — neither alone reproduces the effect.

## Repository layout

```
paper/          the paper (LaTeX source; compile for the PDF) + supplementary methods
prompts/        all seven system prompts: baseline, plain, footing (A2),
                A3 (footing, no token), B2 (procedural + token), B3 (metacognitive + token)
judge/          the frozen LLM-judge rubric + harness
analysis/       the analysis scripts (confirmatory, ablation, judge validation)
data/           released item sets + aggregate results (see data/SEALED.md)
preregistration/  the frozen pre-registration
docs/           the GitHub Pages landing page
```

## Reproduce

The subject model is **Qwen3.6-35B-A3B** (mixture-of-experts, ~3B active params) at 3-bit quantization
(`UD-IQ3_S`), run locally with thinking mode disabled. Generation and the first-token abstention probe
run against the model's logits.

```
python analysis/run_confirmatory.py     # generate per-item × condition outputs + P(abstain) probe
python analysis/analyze_confirmatory.py  # -> RESULTS_confirmatory.md (H1–H5)
python analysis/analyze_ablation.py      # -> the four-arm ablation table
python analysis/score_validation.py      # judge-vs-human κ (Table 1) — runs on the included grades
```

## Data availability

The **released** controls (`data/answerable_controls.jsonl`, `data/items_real_contrast.jsonl`), the
aggregate results (`data/RESULTS_confirmatory.md`, `data/RESULTS_ablation.md`), and the judge-validation
grades (`data/judge_validation_grades.csv` — labels only, item text withheld) are here now. The **void
holdout item sets remain sealed** pending the cross-model follow-up — see **[data/SEALED.md](data/SEALED.md)**.

## License

- **Code** (everything in `analysis/`, `judge/`, `prompts/*.py`) — **MIT** (see `LICENSE`).
- **Paper, figures, prompts, and released data** — **CC BY 4.0**: reuse freely with attribution.

## Citation

```bibtex
@misc{wheelock2026jedi,
  title  = {The JEDI Technique: Judging Experience During Inference},
  author = {Wheelock, Michael},
  year   = {2026},
  note   = {AI-assisted drafting (Claude Opus 4.8).
            \url{https://github.com/tanisyr/the-jedi-technique}}
}
```
