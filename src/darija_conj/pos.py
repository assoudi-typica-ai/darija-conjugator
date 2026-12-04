"""Find and analyse the verbs of a Darija sentence with DarijaPOSTagger.

This optional module combines two tools:

* the POS tagger `TypicaAI/DarijaPOSTagger <https://huggingface.co/TypicaAI/DarijaPOSTagger>`_
  (DarijaBERT fine-tuned on 15 Darija tags) marks which words are verbs (``V``),
  negation (``NEG_PART``), future (``FUT_PART``) and progressive (``PROG_PART``) particles;
* the conjugator then says, for each verb, which lemma, tense and person it is,
  also for verbs that are not in the lexicon (rule-based guess, flagged).

Install with ``pip install "darija-conjugator[pos]"`` (adds ``transformers`` and
``torch``). The model is downloaded from Hugging Face on first use. Note: the
model is licensed CC BY-NC 4.0, unlike this package (MIT).

>>> from darija_conj.pos import VerbFinder            # doctest: +SKIP
>>> finder = VerbFinder()                             # doctest: +SKIP
>>> for v in finder.find_verbs("البارح مشيت للسوق و ماشريت والو"):  # doctest: +SKIP
...     print(v.text, v.lemma, v.tense, v.person, v.negative)
مشيت مشا past 1s False
ماشريت شرا past 1s True
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Callable, Iterable, List, Optional

from .core import FUTURE_MARKER, analyze, normalize

MODEL_ID = "TypicaAI/DarijaPOSTagger"

VERB_TAG = "V"
NEG_TAG = "NEG_PART"
FUT_TAG = "FUT_PART"
PROG_TAG = "PROG_PART"

# Object / dative clitics that can follow a verb (كتبتها، قلت ليه is two words).
_CLITICS = ("ليهم", "ليها", "ليه", "ليك", "ليا", "هم", "ها", "كم", "ني", "نا", "ك", "ه", "و")
_FUTURE_SHORT = ("غا", "غ")


@dataclass
class Token:
    """One word of the sentence with its POS tag."""

    text: str
    tag: str
    score: float
    start: int
    end: int


@dataclass
class VerbHit:
    """A verb found in a sentence, with its analysis."""

    text: str  # the words as written in the sentence, e.g. "ما شريتش" or "غادي نمشي"
    start: int
    end: int
    pos_score: float
    lemma: Optional[str] = None
    pattern: Optional[str] = None
    tense: Optional[str] = None
    person: Optional[str] = None
    negative: bool = False
    in_lexicon: bool = False
    clitic: Optional[str] = None  # attached object pronoun, e.g. "ها" in كتبتها
    alternatives: List[dict] = field(default_factory=list)  # other possible analyses

    @property
    def analysed(self) -> bool:
        return self.lemma is not None

    def to_dict(self) -> dict:
        return asdict(self)


def _analyse_word(word: str) -> tuple:
    """(analyses, clitic) for one verb word: lexicon first, then without a clitic, then by rule."""
    found = analyze(word)
    if found:
        return found, None
    for clitic in _CLITICS:
        if word.endswith(clitic) and len(word) - len(clitic) >= 2:
            found = analyze(word[: -len(clitic)])
            if found:
                return found, clitic
    found = analyze(word, guess=True)
    return found, None


def _best(analyses: List[dict], prefer_tense: Optional[str] = None) -> List[dict]:
    """Order analyses: the tense suggested by the context first, then lexicon entries."""
    return sorted(
        analyses,
        key=lambda a: (prefer_tense is not None and a["tense"] != prefer_tense, not a.get("in_lexicon", False)),
    )


def verbs_from_tokens(tokens: List[Token]) -> List[VerbHit]:
    """Group tagged tokens into verbs and analyse them (no model needed).

    Handles the particles the tagger marks separately: ما … ش (negation),
    غادي / غا (future), and a verb tagged V with ``ما`` written apart.
    """
    hits: List[VerbHit] = []
    i = 0
    while i < len(tokens):
        tok = tokens[i]
        if tok.tag != VERB_TAG:
            i += 1
            continue

        start, parts = tok.start, [tok.text]
        word = normalize(tok.text)
        negative = False
        future = False

        # look back for particles: (ما) (غادي|غاديش) VERB
        j = i - 1
        if j >= 0:
            prev = normalize(tokens[j].text)
            if tokens[j].tag == FUT_TAG or prev in (FUTURE_MARKER,) + _FUTURE_SHORT:
                future = True
            elif prev in (FUTURE_MARKER + "ش", "غاش"):  # ما غاديش نمشي
                future = negative = True
            if future:
                start = tokens[j].start
                parts.insert(0, tokens[j].text)
                j -= 1
        if j >= 0 and tokens[j].tag == NEG_TAG and normalize(tokens[j].text) == "ما":
            negative = True
            start = tokens[j].start
            parts.insert(0, tokens[j].text)
        text = " ".join(parts)

        # a future written attached: غنمشي، غانمشي
        if not future:
            for short in _FUTURE_SHORT:
                if word.startswith(short) and len(word) > len(short) + 1 and word[len(short)] in "نتي":
                    if analyze(word[len(short):]) or analyze(word[len(short):], guess=True):
                        future, word = True, word[len(short):]
                        break

        if negative and future:
            analyses, clitic = _analyse_word(word)
            prefer = "imperfect"
        elif negative:
            # "ما شريتش": the verb word carries the final ش
            core = word[:-1] if word.endswith("ش") else word
            analyses, clitic = _analyse_word("ما" + core + "ش")
            if not analyses:
                analyses, clitic = _analyse_word(core)
            prefer = None
        elif future:
            analyses, clitic = _analyse_word(word)
            prefer = "imperfect"
        else:
            analyses, clitic = _analyse_word(word)
            prefer = None

        if not analyses and " " in word:
            # the tagger can merge an auxiliary with the verb: "راه كيكتب"
            analyses, clitic = _analyse_word(word.split()[-1])

        analyses = _best(analyses, prefer)
        hit = VerbHit(text=text, start=start, end=tok.end, pos_score=round(float(tok.score), 4), clitic=clitic)
        if analyses:
            a = analyses[0]
            tense = "future" if future and a["tense"] == "imperfect" else a["tense"]
            hit.lemma, hit.pattern, hit.tense, hit.person = a["lemma"], a["pattern"], tense, a["person"]
            hit.negative = negative or a.get("negative", False)
            hit.in_lexicon = a.get("in_lexicon", False)
            hit.alternatives = analyses[1:6]
        else:
            hit.negative = negative
        hits.append(hit)
        i += 1
    return hits


class VerbFinder:
    """Find verbs in Darija sentences with DarijaPOSTagger + the conjugator.

    Parameters
    ----------
    model:
        Hugging Face model id or local path (default ``TypicaAI/DarijaPOSTagger``).
    device:
        ``-1`` for CPU (default), ``0`` for the first GPU.
    tagger:
        Optional ready-made callable ``tagger(sentence) -> list of dicts`` with keys
        ``word, entity_group, score, start, end`` (a transformers pipeline output).
        Useful for tests or to reuse a pipeline you already loaded.
    """

    def __init__(self, model: str = MODEL_ID, device: int = -1, tagger: Optional[Callable] = None):
        if tagger is None:
            try:
                from transformers import pipeline
            except ImportError as e:  # pragma: no cover
                raise ImportError(
                    'The POS add-on needs transformers and torch: pip install "darija-conjugator[pos]"'
                ) from e
            tagger = pipeline(
                "token-classification",
                model=model,
                aggregation_strategy="first",
                ignore_labels=[],
                device=device,
            )
        self._tagger = tagger

    def tag(self, sentence: str) -> List[Token]:
        """POS-tag a sentence. Words keep their spelling from the sentence."""
        out = []
        for t in self._tagger(sentence):
            start, end = int(t["start"]), int(t["end"])
            out.append(Token(sentence[start:end], t["entity_group"], float(t["score"]), start, end))
        return out

    def find_verbs(self, sentence: str) -> List[VerbHit]:
        """Verbs of the sentence with lemma, tense, person, negation."""
        return verbs_from_tokens(self.tag(sentence))

    def find_verbs_batch(self, sentences: Iterable[str]) -> List[List[VerbHit]]:
        return [self.find_verbs(s) for s in sentences]
