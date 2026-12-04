"""Tests for the POS add-on.

The unit tests feed recorded DarijaPOSTagger outputs to VerbFinder, so they run
without downloading the model. Set DARIJA_POS_LIVE=1 to also run the real model.
"""

import os

import pytest

from darija_conj.pos import Token, VerbFinder, verbs_from_tokens


def fake_tagger(recorded):
    """A stand-in for the transformers pipeline, returning recorded tags."""

    def tag(sentence):
        out, pos = [], 0
        for word, label in recorded[sentence]:
            start = sentence.index(word, pos)
            pos = start + len(word)
            out.append({"word": word, "entity_group": label, "score": 0.99, "start": start, "end": pos})
        return out

    return tag


# Tags produced by TypicaAI/DarijaPOSTagger on 2026-12-04.
RECORDED = {
    "البارح مشيت للسوق و شريت الخضرة و ماجبتش الخبز": [
        ("البارح", "NOUN"), ("مشيت", "V"), ("للسوق", "NOUN"), ("و", "CONJ"), ("شريت", "V"),
        ("الخضرة", "NOUN"), ("و", "CONJ"), ("ماجبتش", "V"), ("الخبز", "NOUN"),
    ],
    "غادي نمشي للسوق غدا": [("غادي", "PART"), ("نمشي", "V"), ("للسوق", "NOUN"), ("غدا", "ADV")],
    "ما كنعرفش اش بغيتي": [("ما", "NEG_PART"), ("كنعرفش", "V"), ("اش", "PART"), ("بغيتي", "V")],
    "ما غاديش نمشي معاك": [("ما", "NEG_PART"), ("غاديش", "PART"), ("نمشي", "V"), ("معاك", "ADV")],
    "كتبتها البارح و صيفطتها ليه": [
        ("كتبتها", "V"), ("البارح", "ADV"), ("و", "CONJ"), ("صيفطتها", "V"), ("ليه", "PART"),
    ],
    "خويا كيزغرت على صحابو": [("خويا", "NOUN"), ("كيزغرت", "V"), ("على", "PREP"), ("صحابو", "NOUN")],
    "راه كيكتب الدرس": [("راه كيكتب", "V"), ("الدرس", "NOUN")],
    "كنت كنقرا ملي جات ماما": [("كنت كنقرا", "V"), ("ملي", "ADV"), ("جات", "V"), ("ماما", "NOUN")],
    "هوما كيقولو بلي غادي يجيو": [
        ("هوما", "PRON"), ("كيقولو", "V"), ("بلي", "ADV"), ("غادي", "PART"), ("يجيو", "V"),
    ],
}

EXPECTED = {
    "البارح مشيت للسوق و شريت الخضرة و ماجبتش الخبز": [
        ("مشيت", "مشا", "past", "1s", False),
        ("شريت", "شرا", "past", "1s", False),
        ("ماجبتش", "جاب", "past", "1s", True),
    ],
    "غادي نمشي للسوق غدا": [("غادي نمشي", "مشا", "future", "1s", False)],
    "ما كنعرفش اش بغيتي": [("ما كنعرفش", "عرف", "present", "1s", True), ("بغيتي", "بغا", "past", "2ms", False)],
    "ما غاديش نمشي معاك": [("ما غاديش نمشي", "مشا", "future", "1s", True)],
    "كتبتها البارح و صيفطتها ليه": [("كتبتها", "كتب", "past", "1s", False), ("صيفطتها", "صيفط", "past", "1s", False)],
    "خويا كيزغرت على صحابو": [("كيزغرت", "زغرت", "present", "3ms", False)],
    "راه كيكتب الدرس": [("راه كيكتب", "كتب", "present", "3ms", False)],
    "كنت كنقرا ملي جات ماما": [("كنت كنقرا", "قرا", "past_continuous", "1s", False), ("جات", "جا", "past", "3fs", False)],
    "هوما كيقولو بلي غادي يجيو": [("كيقولو", "قال", "present", "3p", False), ("غادي يجيو", "جا", "future", "3p", False)],
}


@pytest.fixture(scope="module")
def finder():
    return VerbFinder(tagger=fake_tagger(RECORDED))


@pytest.mark.parametrize("sentence", list(EXPECTED))
def test_find_verbs(finder, sentence):
    got = [(v.text, v.lemma, v.tense, v.person, v.negative) for v in finder.find_verbs(sentence)]
    assert got == EXPECTED[sentence]


def test_clitic_and_unknown_verb(finder):
    hits = finder.find_verbs("كتبتها البارح و صيفطتها ليه")
    assert hits[0].clitic == "ها" and hits[0].in_lexicon
    unknown = finder.find_verbs("خويا كيزغرت على صحابو")[0]
    assert unknown.lemma == "زغرت" and not unknown.in_lexicon


def test_spans_point_into_the_sentence(finder):
    s = "ما غاديش نمشي معاك"
    v = finder.find_verbs(s)[0]
    assert s[v.start : v.end] == "ما غاديش نمشي"


def test_no_verb():
    assert verbs_from_tokens([Token("الخبز", "NOUN", 0.9, 0, 5)]) == []


@pytest.mark.skipif(os.environ.get("DARIJA_POS_LIVE") != "1", reason="set DARIJA_POS_LIVE=1 to download the model")
def test_live_model():
    finder = VerbFinder()
    for sentence, expected in EXPECTED.items():
        got = [(v.text, v.lemma, v.tense, v.person, v.negative) for v in finder.find_verbs(sentence)]
        assert got == expected, sentence
