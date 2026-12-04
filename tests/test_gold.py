"""Gold paradigms written by hand. Each row: lemma, tense, person, expected form.

These are the forms a native speaker would write in Arabic script. Please add
rows (and fix the engine) whenever you find a wrong form.
"""

import pytest

from darija_conj import conjugate

GOLD = [
    # sound
    ("كتب", "past", "1s", "كتبت"),
    ("كتب", "past", "2fs", "كتبتي"),
    ("كتب", "past", "3fs", "كتبات"),
    ("كتب", "past", "3p", "كتبو"),
    ("كتب", "present", "1s", "كنكتب"),
    ("كتب", "present", "2fs", "كتكتبي"),
    ("كتب", "present", "3p", "كيكتبو"),
    ("كتب", "future", "1p", "غادي نكتبو"),
    ("كتب", "imperative", "2p", "كتبو"),
    ("شرب", "present", "3ms", "كيشرب"),
    ("خرج", "imperfect", "1s", "نخرج"),
    # sound, form II
    ("فكر", "past", "1p", "فكرنا"),
    ("فكر", "present", "2ms", "كتفكر"),
    # quadriliteral and t- forms
    ("سافر", "past", "3fs", "سافرات"),
    ("سافر", "present", "1p", "كنسافرو"),
    ("تكلم", "present", "3ms", "كيتكلم"),
    ("تعلم", "past", "1s", "تعلمت"),
    ("ستعمل", "future", "3p", "غادي يستعملو"),
    # geminate
    ("حط", "past", "1s", "حطيت"),
    ("حط", "past", "3p", "حطو"),
    ("حب", "present", "1s", "كنحب"),
    ("شد", "imperative", "2fs", "شدي"),
    # hollow
    ("قال", "past", "1s", "قلت"),
    ("قال", "past", "3ms", "قال"),
    ("قال", "past", "3fs", "قالت"),
    ("قال", "present", "3ms", "كيقول"),
    ("باع", "present", "1s", "كنبيع"),
    ("باع", "past", "2p", "بعتو"),
    ("شاف", "imperative", "2ms", "شوف"),
    ("جاب", "future", "2fs", "غادي تجيبي"),
    ("دار", "present", "3p", "كيديرو"),
    ("خاف", "present", "1s", "كنخاف"),
    ("كان", "past", "1s", "كنت"),
    ("نام", "present", "3ms", "كينوم"),
    # hollow, form VIII
    ("ختار", "past", "1s", "ختاريت"),
    ("حتاج", "present", "1s", "كنحتاج"),
    # defective
    ("مشا", "past", "1s", "مشيت"),
    ("مشا", "past", "2p", "مشيتو"),
    ("مشا", "past", "3fs", "مشات"),
    ("مشا", "past", "3p", "مشاو"),
    ("مشا", "present", "2fs", "كتمشي"),
    ("مشا", "future", "2fs", "غادي تمشي"),
    ("مشا", "present", "3p", "كيمشيو"),
    ("شرا", "present", "1s", "كنشري"),
    ("بغا", "past", "1s", "بغيت"),
    ("بغا", "present", "1s", "كنبغي"),
    ("قرا", "present", "3ms", "كيقرا"),
    ("قرا", "present", "3p", "كيقراو"),
    ("قرا", "present", "2fs", "كتقراي"),
    ("نسا", "past", "1s", "نسيت"),
    ("عطا", "imperative", "2ms", "عطي"),
    ("بقا", "present", "1p", "كنبقاو"),
    # defective, form II / V
    ("خلا", "present", "3ms", "كيخلي"),
    ("صلا", "past", "1s", "صليت"),
    ("تمشا", "present", "1s", "كنتمشا"),
    ("تسنا", "imperative", "2ms", "تسنا"),
    # irregular
    ("كلا", "present", "1s", "كناكل"),
    ("كلا", "present", "2fs", "كتاكلي"),
    ("كلا", "past", "1s", "كليت"),
    ("كلا", "imperative", "2ms", "كول"),
    ("خدا", "present", "3ms", "كياخد"),
    ("خدا", "imperative", "2p", "خودو"),
    ("جا", "past", "3fs", "جات"),
    ("جا", "present", "1s", "كنجي"),
    ("جا", "imperative", "2ms", "أجي"),
    # past continuous
    ("كتب", "past_continuous", "1s", "كنت كنكتب"),
    ("مشا", "past_continuous", "3fs", "كانت كتمشي"),
]

NEG_GOLD = [
    ("كتب", "past", "1s", "ماكتبتش"),
    ("شرب", "past", "3p", "ماشربوش"),
    ("قال", "present", "3ms", "ماكيقولش"),
    ("مشا", "past", "3ms", "مامشاش"),
    ("كتب", "future", "1s", "ماغاديش نكتب"),
    ("كتب", "imperative", "2ms", "ماتكتبش"),
    ("مشا", "imperative", "2fs", "ماتمشيش"),
    ("كتب", "past_continuous", "1s", "ماكنتش كنكتب"),
]


@pytest.mark.parametrize("lemma,tense,person,expected", GOLD)
def test_gold(lemma, tense, person, expected):
    assert conjugate(lemma, tense, person) == expected


@pytest.mark.parametrize("lemma,tense,person,expected", NEG_GOLD)
def test_gold_negative(lemma, tense, person, expected):
    assert conjugate(lemma, tense, person, negative=True) == expected
