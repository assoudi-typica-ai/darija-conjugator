# Darija Verb Conjugator · مصرّف الأفعال بالدارجة

Conjugate **Moroccan Darija** verbs in **Arabic script**, from Python, the command line, a web demo, or a Colab notebook.

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/assoudi-typica-ai/darija-conjugator/blob/main/notebooks/tutorial.ipynb)

| | |
|---|---|
| Tenses | past (الماضي), present with كـ, bare imperfect, future with غادي, past continuous (كان كـ), imperative |
| Persons | أنا، نتا، نتي، هو، هي، حنا، نتوما، هوما |
| Also | negation (ما…ش), active and passive participles, reverse analysis (form → verb + tense + person), also for verbs not in the lexicon |
| With POS | finds and analyses the verbs of whole sentences with [DarijaPOSTagger](https://huggingface.co/TypicaAI/DarijaPOSTagger) |
| Lexicon | 288 verbs in 9 types; any other verb is conjugated from its spelling and flagged |

## Install

```bash
pip install git+https://github.com/assoudi-typica-ai/darija-conjugator.git
```

No dependencies. Python 3.9+.

## Use from Python

```python
from darija_conj import conjugate, conjugate_all, analyze

conjugate("كتب", "past", "1s")                 # 'كتبت'
conjugate("قال", "present", "3ms")             # 'كيقول'
conjugate("مشا", "future", "2fs")              # 'غادي تمشي'
conjugate("شرب", "past", "3p", negative=True)  # 'ماشربوش'

print(conjugate_all("كلا"))                    # full table + participles
analyze("كيقولو")  # [{'lemma': 'قال', 'tense': 'present', 'person': '3p', ...}]
```

Give the verb as the **3rd person masculine singular past** (هو، الماضي), the usual dictionary form: كتب، قال، مشا، حط. Diacritics are ignored and final ى is read as ا (مشى = مشا).

Persons: `1s` `2ms` `2fs` `3ms` `3fs` `1p` `2p` `3p`.
Tenses: `past` `present` `imperfect` `future` `past_continuous` `imperative`.

## Use from the command line

```bash
darija-conj كتب                      # every tense
darija-conj مشا -t past -t present   # selected tenses
darija-conj قال --negative           # negative forms
darija-conj كتب --json               # machine-readable
darija-conj analyze ماكتبتش           # → كتب, past, negative, أنا
darija-conj analyze كيزغرتو -g        # verb not in the lexicon: guessed by rule
darija-conj verbs "ما كنعرفش اش بغيتي"  # POS add-on: every verb of a sentence
darija-conj list -p hollow           # verbs of one type
```

## Verbs in sentences: POS add-on

The optional `pos` module combines the POS tagger [TypicaAI/DarijaPOSTagger](https://huggingface.co/TypicaAI/DarijaPOSTagger) (DarijaBERT fine-tuned on 15 Darija tags) with the conjugator. The tagger finds the verbs and the particles around them; the conjugator says which verb, tense and person each one is.

```bash
pip install "darija-conjugator[pos] @ git+https://github.com/assoudi-typica-ai/darija-conjugator.git"
```

```python
from darija_conj.pos import VerbFinder

finder = VerbFinder()          # downloads the model on first use; device=0 for GPU
for v in finder.find_verbs("البارح مشيت للسوق و ماجبتش الخبز، و ما غاديش نمشي غدا"):
    print(v.text, v.lemma, v.tense, v.person, v.negative)
# مشيت          مشا  past    1s False
# ماجبتش        جاب  past    1s True
# ما غاديش نمشي  مشا  future  1s True
```

It handles negation written apart (ما كنعرفش), the future (غادي نمشي، ما غاديش نمشي), the past continuous (كنت كنقرا), attached object pronouns (كتبتها → كتب + ها) and verbs missing from the lexicon (flagged `in_lexicon=False`).

`scripts/harvest_verbs.py corpus.txt candidates.csv` runs it over a corpus and lists the verbs the lexicon doesn't know, most frequent first, for review.

Note: the model is licensed CC BY-NC 4.0; it is downloaded at run time, not bundled.

## Web demo (Hugging Face Space)

The online demo runs **this same Python package** in the browser (via [Pyodide](https://pyodide.org)), so there is one codebase for the library, the command line, the notebook and the demo.

- `web/index.html` is the page; `scripts/build_space.py` assembles it with an unchanged copy of `src/darija_conj/`.
- `.github/workflows/deploy-space.yml` runs the tests, then redeploys the Space on every push to `main`. One-time setup: add a `HF_TOKEN` secret (Hugging Face write token) in the repository settings.
- Try it locally: `python scripts/build_space.py && python -m http.server -d build/space`.

## Verb types

| Type | Example | Past 1s | Present 3ms | Imperative | Participle |
|---|---|---|---|---|---|
| `sound` | كتب | كتبت | كيكتب | كتب | كاتب / مكتوب |
| `sound2` (form II) | فكر | فكرت | كيفكر | فكر | مفكر |
| `quad` (4+ letters, ت-, ست-) | سافر، تكلم | سافرت | كيسافر | سافر | مسافر |
| `geminate` | حط | حطيت | كيحط | حط | حاط / محطوط |
| `hollow` | قال، باع | قلت | كيقول | قول | قايل |
| `hollow_quad` (form VIII) | ختار | ختاريت | كيختار | ختار | مختار |
| `defective` | مشا، قرا | مشيت | كيمشي | مشي | ماشي |
| `defective_quad` | خلا، تمشا | خليت | كيخلي | خلي | مخلي |
| `irregular` | كلا، خدا، جا، دا | كليت | كياكل | كول | واكل |

The lexicon is [`src/darija_conj/data/verbs.csv`](src/darija_conj/data/verbs.csv): `lemma, pattern, imperf, gloss_en`. The `imperf` column is only needed when the spelling doesn't predict the present stem (قال → قول, باع → بيع, قرا → قرا). **To add a verb, add a line.**

## Data

`data/paradigms.csv` has every lexicon verb × tense × person, affirmative and negative, plus participles (26k rows). It is generated from the code (`python scripts/export_paradigms.py`), and a test fails if it is out of date.

## Quality

- `tests/test_gold.py`: hand-written reference forms (75 cases). Every lexicon verb is also checked to produce a full table.
- `tests/test_pos.py`: verb finding on recorded DarijaPOSTagger outputs (runs without the model); `DARIJA_POS_LIVE=1 pytest tests/test_pos.py` runs the real model.
- `scripts/check_against_doda.py` compares the present-tense stem vowel of hollow and defective verbs with [DODa](https://github.com/darija-open-dataset/dataset) (not bundled; DODa is CC BY-NC). Current result: 50 of 52 matched verbs agree; the 2 differences are homographs (قرا *read* vs قرّا *teach*, طفا vs طفّا).

## Limits (v0.1)

- Arabic script only; one standard variety (كـ, غادي). Regional variants (تـ، غا) and Latin/Arabizi output are planned.
- Object and dative clitics (كتبتها، قلت ليه) are recognised by the POS add-on but not generated yet.
- Passive participles are built from the verb's shape, also for intransitive verbs where they aren't used.
- The lexicon was assembled from earlier research notes and needs a native-speaker review; please report any wrong form.

## License

Code: MIT. Lexicon (`verbs.csv`) and generated data: CC BY 4.0.
