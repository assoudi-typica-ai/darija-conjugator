"""Rule-based conjugation engine for Moroccan Darija verbs (Arabic script).

Design
------
Every verb belongs to a *pattern* (morphological class). A pattern decides:

* the perfective (past) forms, built from the lemma (3rd person masc. sing. past);
* the imperfective stem, which carries the person prefixes ن / ت / ي;
* the imperative and the participles.

The lexicon (``data/verbs.csv``) stores the lemma, its pattern and, when it
cannot be predicted from the spelling, its imperfective stem (e.g. قال → قول,
باع → بيع). Truly irregular verbs are listed in ``IRREGULARS`` below.
"""

from __future__ import annotations

import csv
import re
from dataclasses import dataclass, field
from functools import lru_cache
from importlib import resources
from typing import Dict, List, Optional

# --------------------------------------------------------------------------
# Persons
# --------------------------------------------------------------------------

PERSONS: List[str] = ["1s", "2ms", "2fs", "3ms", "3fs", "1p", "2p", "3p"]

PRONOUNS: Dict[str, str] = {
    "1s": "أنا",
    "2ms": "نتا",
    "2fs": "نتي",
    "3ms": "هو",
    "3fs": "هي",
    "1p": "حنا",
    "2p": "نتوما",
    "3p": "هوما",
}

PERSON_LABELS_EN: Dict[str, str] = {
    "1s": "I",
    "2ms": "you (m.)",
    "2fs": "you (f.)",
    "3ms": "he",
    "3fs": "she",
    "1p": "we",
    "2p": "you (pl.)",
    "3p": "they",
}

IMPERATIVE_PERSONS = ["2ms", "2fs", "2p"]

TENSES: List[str] = [
    "past",
    "present",
    "imperfect",
    "future",
    "past_continuous",
    "imperative",
]

TENSE_LABELS: Dict[str, str] = {
    "past": "الماضي (past)",
    "present": "الحاضر (present, كـ)",
    "imperfect": "المضارع بلا كـ (bare imperfect)",
    "future": "المستقبل (future, غادي)",
    "past_continuous": "الماضي المستمر (was doing)",
    "imperative": "الأمر (imperative)",
}

PATTERNS = [
    "sound",  # كتب  (form I, 3 consonants)
    "sound2",  # فكر  (form II, written with 3 letters, doubled middle)
    "quad",  # سافر، ترجم، تكلم، ستعمل (4+ letters, sound)
    "geminate",  # حط، شد
    "hollow",  # قال/قول، باع/بيع
    "hollow_quad",  # ختار، حتاج
    "defective",  # مشا/مشي، قرا/قرا
    "defective_quad",  # خلا/خلي، تمشا
    "irregular",  # كلا، خدا، جا، دا
]

_PREFIX = {"1s": "ن", "2ms": "ت", "2fs": "ت", "3ms": "ي", "3fs": "ت", "1p": "ن", "2p": "ت", "3p": "ي"}

FUTURE_MARKER = "غادي"
PRESENT_MARKER = "ك"

# Irregular verbs: anything given here overrides the generic rules.
IRREGULARS: Dict[str, dict] = {
    "كلا": {
        "past_stem": "كل",
        "imperf": "اكل",
        "imperative": {"2ms": "كول", "2fs": "كولي", "2p": "كولو"},
        "active_participle": ("واكل", "واكلة", "واكلين"),
        "passive_participle": ("مكول", "مكولة", "مكولين"),
    },
    "خدا": {
        "past_stem": "خد",
        "imperf": "اخد",
        "imperative": {"2ms": "خود", "2fs": "خودي", "2p": "خودو"},
        "active_participle": ("واخد", "واخدة", "واخدين"),
        "passive_participle": ("مخدي", "مخدية", "مخديين"),
    },
    "جا": {
        "past_stem": "ج",
        "imperf": "جي",
        "imperative": {"2ms": "أجي", "2fs": "أجي", "2p": "أجيو"},
        "active_participle": ("جاي", "جاية", "جايين"),
        "passive_participle": None,
    },
    "دا": {
        "past_stem": "د",
        "imperf": "دي",
        "imperative": {"2ms": "دي", "2fs": "دي", "2p": "ديو"},
        "active_participle": ("داي", "داية", "دايين"),
        "passive_participle": ("مدي", "مدية", "مديين"),
    },
}

_TASHKEEL = re.compile("[ً-ٰٟـ]")


def normalize(word: str) -> str:
    """Normalize user input: strip diacritics/tatweel, final ى → ا, trim."""
    word = _TASHKEEL.sub("", word.strip())
    if word.endswith("ى"):
        word = word[:-1] + "ا"
    return word


# --------------------------------------------------------------------------
# Lexicon
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class Verb:
    lemma: str
    pattern: str
    imperf: str
    gloss_en: str = ""
    in_lexicon: bool = True


@lru_cache(maxsize=1)
def _load_lexicon() -> Dict[str, Verb]:
    lex: Dict[str, Verb] = {}
    path = resources.files("darija_conj") / "data" / "verbs.csv"
    with path.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            lemma = normalize(row["lemma"])
            pattern = row["pattern"].strip()
            imperf = normalize(row.get("imperf") or "") or _default_imperf(lemma, pattern)
            lex.setdefault(lemma, Verb(lemma, pattern, imperf, row.get("gloss_en", "").strip()))
    return lex


def lexicon() -> Dict[str, Verb]:
    """Return the bundled lexicon as ``{lemma: Verb}``."""
    return dict(_load_lexicon())


def _default_imperf(lemma: str, pattern: str) -> str:
    if pattern == "irregular":
        return IRREGULARS[lemma]["imperf"]
    if pattern in ("defective", "defective_quad"):
        return lemma[:-1] + "ي"
    if pattern == "hollow":
        # Without the lexicon we cannot know if the vowel is و or ي; و is
        # the more frequent one (قال/يقول، شاف/يشوف).
        return lemma[0] + "و" + lemma[2:]
    return lemma


def guess_pattern(lemma: str) -> str:
    """Guess the pattern of a lemma that is not in the lexicon."""
    n = len(lemma)
    if lemma in IRREGULARS:
        return "irregular"
    if n == 2:
        return "geminate"
    if n == 3 and lemma[1] == "ا":
        return "hollow"
    if lemma.endswith("ا"):
        return "defective" if n == 3 else "defective_quad"
    if n == 3:
        return "sound"
    if n >= 4 and lemma[-2] == "ا" and lemma[0] in "حخرشس" and lemma[1] == "ت":
        return "hollow_quad"
    return "quad"


def get_verb(lemma: str, pattern: Optional[str] = None) -> Verb:
    """Look a verb up in the lexicon, or build one from a guessed pattern."""
    lemma = normalize(lemma)
    if not lemma:
        raise ValueError("empty verb")
    lex = _load_lexicon()
    if pattern is None and lemma in lex:
        return lex[lemma]
    if pattern is not None and pattern not in PATTERNS:
        raise ValueError(f"unknown pattern {pattern!r}; choose from {PATTERNS}")
    if lemma in lex and pattern == lex[lemma].pattern:
        return lex[lemma]
    pat = pattern or guess_pattern(lemma)
    if pat == "irregular" and lemma not in IRREGULARS:
        raise ValueError(f"{lemma} is not a known irregular verb")
    return Verb(lemma, pat, _default_imperf(lemma, pat), "", in_lexicon=False)


# --------------------------------------------------------------------------
# Building blocks
# --------------------------------------------------------------------------


def _attach(stem: str, person: str) -> str:
    """Add the 2fs (ي) or plural (و) ending to an imperfective/imperative stem."""
    if person == "2fs":
        return stem if stem.endswith("ي") else stem + "ي"
    if person in ("1p", "2p", "3p"):
        return stem + "و"
    return stem


def _imperfect(verb: Verb, person: str) -> str:
    return _attach(_PREFIX[person] + verb.imperf, person)


def _past(verb: Verb, person: str) -> str:
    lemma, pat = verb.lemma, verb.pattern

    if pat in ("sound", "sound2", "quad"):
        suffix = {"1s": "ت", "2ms": "تي", "2fs": "تي", "3ms": "", "3fs": "ات", "1p": "نا", "2p": "تو", "3p": "و"}
        return lemma + suffix[person]

    if pat == "geminate":
        suffix = {"1s": "يت", "2ms": "يتي", "2fs": "يتي", "3ms": "", "3fs": "ات", "1p": "ينا", "2p": "يتو", "3p": "و"}
        return lemma + suffix[person]

    if pat == "hollow":
        short = lemma[0] + lemma[2:]  # قال → قل
        suffix = {"1s": "ت", "2ms": "تي", "2fs": "تي", "1p": "نا", "2p": "تو"}
        if person in suffix:
            return short + suffix[person]
        return lemma + {"3ms": "", "3fs": "ت", "3p": "و"}[person]

    if pat == "hollow_quad":
        suffix = {"1s": "يت", "2ms": "يتي", "2fs": "يتي", "3ms": "", "3fs": "ت", "1p": "ينا", "2p": "يتو", "3p": "و"}
        return lemma + suffix[person]

    if pat in ("defective", "defective_quad", "irregular"):
        stem = IRREGULARS[lemma]["past_stem"] if pat == "irregular" else lemma[:-1]
        suffix = {"1s": "يت", "2ms": "يتي", "2fs": "يتي", "3ms": "ا", "3fs": "ات", "1p": "ينا", "2p": "يتو", "3p": "او"}
        return stem + suffix[person]

    raise ValueError(f"unknown pattern {pat}")


def _imperative(verb: Verb, person: str) -> str:
    if verb.pattern == "irregular":
        return IRREGULARS[verb.lemma]["imperative"][person]
    return _attach(verb.imperf, person)


def participles(verb: Verb) -> Dict[str, Optional[tuple]]:
    """Active and passive participles as (masc. sg., fem. sg., plural)."""
    lemma, pat, imperf = verb.lemma, verb.pattern, verb.imperf

    def mfp(ms: str) -> tuple:
        if ms.endswith("ي"):
            return ms, ms + "ة", ms + "ين"
        return ms, ms + "ة", ms + "ين"

    active = passive = None
    if pat == "irregular":
        info = IRREGULARS[lemma]
        return {"active": info["active_participle"], "passive": info["passive_participle"]}
    if pat == "sound":
        active = mfp(lemma[0] + "ا" + lemma[1:])  # كاتب
        passive = mfp("م" + lemma[:2] + "و" + lemma[2])  # مكتوب
    elif pat == "geminate":
        active = mfp(lemma[0] + "ا" + lemma[1])  # حاط
        passive = mfp("م" + lemma + "و" + lemma[1])  # محطوط
    elif pat == "hollow":
        active = mfp(lemma[0] + "اي" + lemma[2])  # قايل
    elif pat == "defective":
        stem = lemma[:-1]
        active = mfp(stem[0] + "ا" + stem[1:] + "ي")  # ماشي
        passive = mfp("م" + stem + "ي")  # مشري
    elif pat in ("sound2", "quad", "hollow_quad"):
        active = mfp("م" + lemma)  # مفكر، مسافر، متكلم، مختار
    elif pat == "defective_quad":
        stem = imperf[:-1] + "ي" if imperf.endswith("ا") else imperf
        active = mfp("م" + stem)  # مخلي، متمشي
    return {"active": active, "passive": passive}


# --------------------------------------------------------------------------
# Public API
# --------------------------------------------------------------------------


def _negate(form: str) -> str:
    return "ما" + form + "ش"


def conjugate(
    lemma: str,
    tense: str = "present",
    person: str = "1s",
    negative: bool = False,
    pattern: Optional[str] = None,
) -> str:
    """Conjugate one verb for one tense and person.

    >>> conjugate("كتب", "past", "1s")
    'كتبت'
    >>> conjugate("قال", "present", "3ms")
    'كيقول'
    >>> conjugate("مشا", "future", "2fs")
    'غادي تمشي'
    >>> conjugate("شرب", "past", "3p", negative=True)
    'ماشربوش'
    """
    verb = get_verb(lemma, pattern)
    if tense not in TENSES:
        raise ValueError(f"unknown tense {tense!r}; choose from {TENSES}")
    if person not in PERSONS:
        raise ValueError(f"unknown person {person!r}; choose from {PERSONS}")

    if tense == "imperative":
        if person not in IMPERATIVE_PERSONS:
            raise ValueError("the imperative only exists for 2ms, 2fs and 2p")
        if negative:  # negative imperative uses the imperfect: ماتكتبش
            return _negate(_imperfect(verb, person))
        return _imperative(verb, person)

    if tense == "past":
        form = _past(verb, person)
        return _negate(form) if negative else form

    if tense == "imperfect":
        form = _imperfect(verb, person)
        return _negate(form) if negative else form

    if tense == "present":
        form = PRESENT_MARKER + _imperfect(verb, person)
        return _negate(form) if negative else form

    if tense == "future":
        marker = _negate(FUTURE_MARKER) if negative else FUTURE_MARKER
        return f"{marker} {_imperfect(verb, person)}"

    if tense == "past_continuous":
        kan = _past(get_verb("كان"), person)
        if negative:
            kan = _negate(kan)
        return f"{kan} {PRESENT_MARKER}{_imperfect(verb, person)}"

    raise AssertionError(tense)


@dataclass
class Table:
    """A full conjugation table for one verb."""

    lemma: str
    pattern: str
    gloss_en: str
    in_lexicon: bool
    negative: bool
    tenses: Dict[str, Dict[str, str]] = field(default_factory=dict)
    participles: Dict[str, Optional[tuple]] = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "lemma": self.lemma,
            "pattern": self.pattern,
            "gloss_en": self.gloss_en,
            "in_lexicon": self.in_lexicon,
            "negative": self.negative,
            "tenses": self.tenses,
            "participles": {k: list(v) if v else None for k, v in self.participles.items()},
        }

    def to_rows(self) -> List[dict]:
        rows = []
        for tense, forms in self.tenses.items():
            for person, form in forms.items():
                rows.append(
                    {
                        "lemma": self.lemma,
                        "pattern": self.pattern,
                        "tense": tense,
                        "person": person,
                        "pronoun": PRONOUNS[person],
                        "negative": self.negative,
                        "form": form,
                    }
                )
        return rows

    def __str__(self) -> str:  # pretty text table
        lines = [f"{self.lemma}  [{self.pattern}]" + (f"  – {self.gloss_en}" if self.gloss_en else "")]
        if not self.in_lexicon:
            lines.append("  (not in the lexicon: pattern guessed from spelling, please check)")
        for tense, forms in self.tenses.items():
            lines.append(f"\n{TENSE_LABELS[tense]}")
            for person, form in forms.items():
                lines.append(f"  {PRONOUNS[person]:<6} {form}")
        act, pas = self.participles.get("active"), self.participles.get("passive")
        if act or pas:
            lines.append("\nاسم الفاعل/المفعول (participles)")
            if act:
                lines.append("  active:  " + " / ".join(act))
            if pas:
                lines.append("  passive: " + " / ".join(pas))
        return "\n".join(lines)


def conjugate_all(
    lemma: str,
    tenses: Optional[List[str]] = None,
    negative: bool = False,
    pattern: Optional[str] = None,
) -> Table:
    """Full table for a verb: every requested tense × person, plus participles."""
    verb = get_verb(lemma, pattern)
    table = Table(verb.lemma, verb.pattern, verb.gloss_en, verb.in_lexicon, negative)
    for tense in tenses or TENSES:
        persons = IMPERATIVE_PERSONS if tense == "imperative" else PERSONS
        table.tenses[tense] = {p: conjugate(verb.lemma, tense, p, negative, verb.pattern) for p in persons}
    table.participles = participles(verb)
    return table


@lru_cache(maxsize=1)
def _reverse_index() -> Dict[str, List[dict]]:
    index: Dict[str, List[dict]] = {}
    for verb in _load_lexicon().values():
        for neg in (False, True):
            table = conjugate_all(verb.lemma, negative=neg, pattern=verb.pattern)
            for row in table.to_rows():
                index.setdefault(row["form"], []).append(
                    {k: row[k] for k in ("lemma", "pattern", "tense", "person", "negative")}
                )
        for kind, forms in table.participles.items():
            if forms:
                for form, label in zip(forms, ("ms", "fs", "p")):
                    index.setdefault(form, []).append(
                        {"lemma": verb.lemma, "pattern": verb.pattern, "tense": f"{kind}_participle", "person": label, "negative": False}
                    )
    return index


def analyze(form: str) -> List[dict]:
    """Find which lexicon verb(s), tense(s) and person(s) produce ``form``.

    >>> analyze("كيقولو")[0]["lemma"]
    'قال'
    """
    form = normalize(form)
    return list(_reverse_index().get(form, []))
