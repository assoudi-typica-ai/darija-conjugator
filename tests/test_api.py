import json

import pytest

from darija_conj import (
    IMPERATIVE_PERSONS,
    PERSONS,
    TENSES,
    analyze,
    conjugate,
    conjugate_all,
    get_verb,
    guess_pattern,
    lexicon,
    normalize,
)
from darija_conj.cli import main


def test_lexicon_loads():
    lex = lexicon()
    assert len(lex) > 250
    assert lex["قال"].imperf == "قول"


@pytest.mark.parametrize("lemma", sorted(lexicon()))
def test_every_lexicon_verb_conjugates(lemma):
    table = conjugate_all(lemma)
    for tense in TENSES:
        persons = IMPERATIVE_PERSONS if tense == "imperative" else PERSONS
        assert list(table.tenses[tense]) == persons
        for form in table.tenses[tense].values():
            assert form and " " not in form.strip() or tense in ("future", "past_continuous")


def test_normalize():
    assert normalize(" مشى ") == "مشا"
    assert normalize("كَتَبَ") == "كتب"
    assert conjugate("مشى", "past", "1s") == "مشيت"


@pytest.mark.parametrize(
    "lemma,pattern",
    [("حط", "geminate"), ("قال", "hollow"), ("مشا", "defective"), ("كتب", "sound"), ("ترجم", "quad"), ("سالا", "defective_quad")],
)
def test_guess_pattern(lemma, pattern):
    assert guess_pattern(lemma) == pattern


def test_unknown_verb_is_flagged():
    v = get_verb("زغرت")
    assert not v.in_lexicon
    assert conjugate("زغرت", "past", "1s") == "زغرتت"


def test_errors():
    with pytest.raises(ValueError):
        conjugate("كتب", "imperative", "1s")
    with pytest.raises(ValueError):
        conjugate("كتب", "aorist", "1s")
    with pytest.raises(ValueError):
        conjugate("", "past", "1s")


def test_analyze_roundtrip():
    res = analyze("كيقولو")
    assert {"lemma": "قال", "pattern": "hollow", "tense": "present", "person": "3p", "negative": False, "in_lexicon": True} in res
    assert any(r["lemma"] == "كتب" and r["negative"] for r in analyze("ماكتبتش"))
    assert any(r["tense"] == "active_participle" for r in analyze("كاتب"))


def test_table_serialization():
    d = conjugate_all("كتب").to_dict()
    json.dumps(d, ensure_ascii=False)
    assert d["participles"]["active"][0] == "كاتب"


def test_cli(capsys):
    assert main(["كتب", "-t", "past"]) == 0
    out = capsys.readouterr().out
    assert "كتبت" in out
    assert main(["analyze", "كنقول"]) == 0
    assert "قال" in capsys.readouterr().out
    assert main(["كتب", "--json", "-t", "present"]) == 0
    assert json.loads(capsys.readouterr().out)["tenses"]["present"]["1s"] == "كنكتب"


@pytest.mark.parametrize(
    "form,lemma,tense,person,negative",
    [
        ("كيزغرتو", "زغرت", "present", "3p", False),
        ("زغرتت", "زغرت", "past", "1s", False),
        ("ماكيزغرتش", "زغرت", "present", "3ms", True),
        ("كيدهنو", "دهن", "present", "3p", False),
        ("دهنات", "دهن", "past", "3fs", False),
        ("كيشوطو", "شاط", "present", "3p", False),
    ],
)
def test_guess_unknown_verbs(form, lemma, tense, person, negative):
    assert analyze(form) == []  # not in the lexicon
    best = analyze(form, guess=True)[0]
    assert (best["lemma"], best["tense"], best["person"], best["negative"], best["in_lexicon"]) == (
        lemma, tense, person, negative, False,
    )
