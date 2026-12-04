"""Export every lexicon verb x tense x person (affirmative + negative) to CSV.

The output is what we publish as a Hugging Face dataset.
Usage: python scripts/export_paradigms.py data/paradigms.csv
"""

import csv
import sys

from darija_conj import conjugate_all, lexicon


def main(out: str) -> None:
    fields = ["lemma", "pattern", "gloss_en", "tense", "person", "pronoun", "negative", "form"]
    n = 0
    with open(out, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for verb in lexicon().values():
            for neg in (False, True):
                table = conjugate_all(verb.lemma, negative=neg, pattern=verb.pattern)
                for row in table.to_rows():
                    row["gloss_en"] = verb.gloss_en
                    w.writerow(row)
                    n += 1
            for kind, forms in table.participles.items():
                for form, label in zip(forms or (), ("ms", "fs", "p")):
                    w.writerow({"lemma": verb.lemma, "pattern": verb.pattern, "gloss_en": verb.gloss_en,
                                "tense": f"{kind}_participle", "person": label, "pronoun": "",
                                "negative": False, "form": form})
                    n += 1
    print(f"wrote {n} rows to {out}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "data/paradigms.csv")
