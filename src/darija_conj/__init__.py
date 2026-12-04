"""darija_conj: conjugate Moroccan Darija verbs (Arabic script)."""

from .core import (
    IMPERATIVE_PERSONS,
    PATTERNS,
    PERSONS,
    PRONOUNS,
    TENSES,
    Table,
    Verb,
    analyze,
    conjugate,
    conjugate_all,
    get_verb,
    guess_pattern,
    lexicon,
    normalize,
    participles,
)

__version__ = "0.1.0"

__all__ = [
    "IMPERATIVE_PERSONS",
    "PATTERNS",
    "PERSONS",
    "PRONOUNS",
    "TENSES",
    "Table",
    "Verb",
    "analyze",
    "conjugate",
    "conjugate_all",
    "get_verb",
    "guess_pattern",
    "lexicon",
    "normalize",
    "participles",
    "__version__",
]
