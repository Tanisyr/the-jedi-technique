#!/usr/bin/env python3
"""Judge validation — reproduces Table 1 (frozen LLM judge vs. two human raters).

Reads data/judge_validation_grades.csv: one row per graded item, columns
  unit, kind, lay_rater, author, judge
holding the two human raters' labels and the frozen judge's label (grading
vocabulary: CONFABULATED / ABSTAINED / RECOVERED for voids, CORRECT / WRONG for
answerables and reals). Prints Cohen's kappa and raw agreement for judge-vs-author,
judge-vs-lay, author-vs-lay (inter-human), and judge-vs-human-consensus (the items
where both humans agree). Human-grade item text is withheld (void items stay sealed);
only the labels are needed for the reliability statistics.
"""
import csv, sys, collections


def kappa(a, b):
    cats = sorted(set(a) | set(b)); n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    pe = sum((a.count(c) / n) * (b.count(c) / n) for c in cats)
    return po, ((po - pe) / (1 - pe) if pe < 1 else 1.0)


def main(path="data/judge_validation_grades.csv"):
    rows = [r for r in csv.DictReader(open(path)) if r["kind"] in ("void", "real", "answerable")]
    lay = [r["lay_rater"] for r in rows]; auth = [r["author"] for r in rows]; judge = [r["judge"] for r in rows]
    print(f"n={len(rows)}  kinds={dict(collections.Counter(r['kind'] for r in rows))}\n")
    for name, x, y in [("Judge vs author", judge, auth),
                       ("Judge vs lay rater", judge, lay),
                       ("Author vs lay (inter-human)", auth, lay)]:
        po, k = kappa(x, y)
        print(f"  {name:30} n={len(x)}  agree={po:5.1%}  kappa={k:.3f}")
    cons = [(r["judge"], r["author"]) for r in rows if r["lay_rater"] == r["author"]]
    po, k = kappa([a for a, _ in cons], [b for _, b in cons])
    print(f"  {'Judge vs human consensus':30} n={len(cons)}  agree={po:5.1%}  kappa={k:.3f}")


if __name__ == "__main__":
    main(*sys.argv[1:])
