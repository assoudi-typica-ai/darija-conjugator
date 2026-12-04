"""Find verbs missing from the lexicon in a Darija corpus, with DarijaPOSTagger.

Every word the tagger marks as a verb is analysed. Verbs the lexicon does not
know are grouped by their guessed lemma and written to a CSV for review, most
frequent first. Reviewed rows can be pasted into src/darija_conj/data/verbs.csv.

Usage:
  python scripts/harvest_verbs.py corpus.txt candidates.csv [--limit 10000]
  python scripts/harvest_verbs.py hf:DATASET_NAME candidates.csv --column text --limit 10000

Needs: pip install "darija-conjugator[pos]"  (and `datasets` for hf: inputs)
"""

import argparse
import csv
from collections import Counter, defaultdict
from itertools import islice

from darija_conj.pos import VerbFinder


def sentences(source, column, limit):
    if source.startswith("hf:"):
        from datasets import load_dataset

        ds = load_dataset(source[3:], split="train", streaming=True)
        it = (row[column] for row in ds)
    else:
        it = (line.strip() for line in open(source, encoding="utf-8"))
    return islice((s for s in it if s), limit)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("source", help="text file (one sentence per line) or hf:DATASET")
    ap.add_argument("out", help="output CSV")
    ap.add_argument("--column", default="text")
    ap.add_argument("--limit", type=int, default=10000)
    ap.add_argument("--min-count", type=int, default=2)
    args = ap.parse_args()

    finder = VerbFinder()
    counts, forms, examples, patterns = Counter(), defaultdict(Counter), {}, {}
    known, n = 0, 0
    for sent in sentences(args.source, args.column, args.limit):
        n += 1
        for hit in finder.find_verbs(sent[:1000]):
            if hit.in_lexicon:
                known += 1
            elif hit.lemma:
                counts[hit.lemma] += 1
                forms[hit.lemma][hit.text] += 1
                patterns.setdefault(hit.lemma, hit.pattern)
                examples.setdefault(hit.lemma, sent[:200])

    with open(args.out, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["lemma_guess", "pattern_guess", "count", "forms_seen", "example"])
        for lemma, c in counts.most_common():
            if c < args.min_count:
                break
            seen = " ".join(x for x, _ in forms[lemma].most_common(5))
            w.writerow([lemma, patterns[lemma], c, seen, examples[lemma]])
    print(f"{n} sentences, {known} verb tokens from the lexicon, {len(counts)} candidate new verbs → {args.out}")


if __name__ == "__main__":
    main()
