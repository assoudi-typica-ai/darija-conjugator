"""Command-line interface: ``darija-conj``."""

from __future__ import annotations

import argparse
import json
import sys

from . import __version__
from .core import PATTERNS, PRONOUNS, TENSES, analyze, conjugate_all, lexicon


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="darija-conj",
        description="Conjugate Moroccan Darija verbs (Arabic script). "
        "Give the verb as the 3rd person masc. singular past, e.g. كتب، قال، مشا.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="cmd")

    c = sub.add_parser("conj", help="conjugate a verb (default command)")
    c.add_argument("verb")
    c.add_argument("-t", "--tense", action="append", choices=TENSES, help="tense(s) to show (repeatable); default: all")
    c.add_argument("-n", "--negative", action="store_true", help="negative forms (ما...ش)")
    c.add_argument("-p", "--pattern", choices=PATTERNS, help="force a verb pattern")
    c.add_argument("--json", action="store_true", help="print JSON")

    a = sub.add_parser("analyze", help="find the verb, tense and person of a conjugated form")
    a.add_argument("form")
    a.add_argument("-g", "--guess", action="store_true", help="also analyse verbs that are not in the lexicon (by rule)")
    a.add_argument("--json", action="store_true")

    v = sub.add_parser("verbs", help='find the verbs of a sentence with DarijaPOSTagger (needs "darija-conjugator[pos]")')
    v.add_argument("sentence")
    v.add_argument("--json", action="store_true")

    l = sub.add_parser("list", help="list the verbs in the lexicon")
    l.add_argument("-p", "--pattern", choices=PATTERNS)

    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] not in {"conj", "analyze", "verbs", "list", "-h", "--help", "--version"}:
        argv = ["conj"] + argv
    args = parser.parse_args(argv)

    if args.cmd == "conj":
        table = conjugate_all(args.verb, tenses=args.tense, negative=args.negative, pattern=args.pattern)
        print(json.dumps(table.to_dict(), ensure_ascii=False, indent=2) if args.json else table)
    elif args.cmd == "analyze":
        res = analyze(args.form, guess=args.guess)
        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        elif not res:
            print("no analysis found (the verb may be missing from the lexicon)")
        else:
            if res and not res[0].get("in_lexicon", True):
                print(f"(guessed: showing the 3 most likely of {len(res)} readings)")
                res = res[:3]
            for r in res:
                neg = " negative" if r["negative"] else ""
                pron = PRONOUNS.get(r["person"], r["person"])
                lex = "" if r.get("in_lexicon", True) else "  [guessed, not in lexicon]"
                print(f"{r['lemma']}  {r['tense']}{neg}  {pron} ({r['person']}){lex}")
    elif args.cmd == "verbs":
        from .pos import VerbFinder

        hits = VerbFinder().find_verbs(args.sentence)
        if args.json:
            print(json.dumps([h.to_dict() for h in hits], ensure_ascii=False, indent=2))
        for h in [] if args.json else hits:
            if not h.analysed:
                print(f"{h.text}  →  (verb, no analysis found)")
                continue
            neg = " negative" if h.negative else ""
            extra = (f" +{h.clitic}" if h.clitic else "") + ("" if h.in_lexicon else "  [guessed, not in lexicon]")
            print(f"{h.text}  →  {h.lemma}  {h.tense}{neg}  {PRONOUNS.get(h.person, h.person)}{extra}")
    elif args.cmd == "list":
        for v in lexicon().values():
            if args.pattern in (None, v.pattern):
                print(f"{v.lemma}\t{v.pattern}\t{v.imperf}\t{v.gloss_en}")
    else:
        parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
