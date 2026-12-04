"""Compare imperfective stem vowels of hollow/defective verbs with DODa.

DODa (https://github.com/darija-open-dataset/dataset) is licensed CC BY-NC 4.0,
so it is NOT bundled here. Point this script at a local copy of DODa's
"syntactic categories" folder (e.g. from `pip download pydoda`).

Usage: python scripts/check_against_doda.py "<path>/syntactic categories"
"""

import csv
import re
import sys
from pathlib import Path

from darija_conj import lexicon


def main(folder: str) -> None:
    folder = Path(folder)
    verbs = list(csv.DictReader(open(folder / "verbs.csv", encoding="utf-8")))
    present = list(csv.DictReader(open(folder / "conjug_present.csv", encoding="utf-8")))

    # conjug_present.csv has a Latin "root" column; rows are not aligned with
    # the other files, so we join on the Latin spellings listed in verbs.csv.
    root_to_present = {}
    for row in present:
        root_to_present.setdefault(row["root"].strip().lower(), row)

    agree = disagree = missing = 0
    for v in lexicon().values():
        if v.pattern not in ("hollow", "defective", "defective_quad"):
            continue
        latin = set()
        for row in verbs:
            if row["darija_ar"].replace("ّ", "").replace("ى", "ا") == v.lemma:
                latin |= {row[k].strip() for k in ("n1", "n2", "n3", "n4", "n5", "n6") if row[k].strip()}
        row = next((root_to_present[l.lower()] for l in sorted(latin) if l.lower() in root_to_present), None)
        if row is None:
            missing += 1
            continue
        howa = row["howa"].lower()  # e.g. kaygoul, kaybi3, kaymchi, kayqra
        if v.pattern == "hollow":
            doda = "و" if re.search(r"(ou|o|u)(ch|kh|gh|sh|\w)$", howa) else "ي" if re.search(r"(i|ee)(ch|kh|gh|sh|\w)$", howa) else "ا"
            ours = v.imperf[1]
        else:
            doda = "ي" if howa.endswith("i") else "ا" if howa.endswith("a") else "?"
            ours = v.imperf[-1]
        ok = doda == ours
        agree += ok
        disagree += not ok
        if not ok:
            print(f"DIFF {v.lemma}: ours={v.imperf} doda={howa}")
    print(f"agree={agree} disagree={disagree} not_found_in_doda={missing}")


if __name__ == "__main__":
    main(sys.argv[1])
