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
    conjugate_verb,
    get_verb,
    guess_analyses,
    guess_pattern,
    lexicon,
    normalize,
    participles,
)

__version__ = "0.2.0"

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
    "conjugate_verb",
    "get_verb",
    "guess_analyses",
    "guess_pattern",
    "lexicon",
    "normalize",
    "participles",
    "__version__",
]
