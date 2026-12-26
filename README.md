# Old Tamil and Hindi font fixer

Text copied from old PDFs often comes out as junk, because it was typed in a font made before Unicode, such as Bamini or Kruti Dev. This small model turns it back into real Tamil or Hindi and leaves English alone.

| Copied text | Fixed text |
|---|---|
| `jkpo;ehL muR mwptpg;G Notice No. 14` | தமிழ்நாடு அரசு அறிவிப்பு Notice No. 14 |
| `îI›ï£´ Üó² ÜPMŠ¹ Dt. 12.05.2024` | தமிழ்நாடு அரசு அறிவிப்பு Dt. 12.05.2024 |
| `Hkkjr ljdkj dk;kZy;` | भारत सरकार कार्यालय |

**[Try it in your browser](https://huggingface.co/spaces/tejes49/indic-old-font-fixer-demo)** (your text is not uploaded) | [Model](https://huggingface.co/tejes49/indic-old-font-fixer) | [Test set](https://huggingface.co/datasets/tejes49/indic-old-font-test)

## Use it

```bash
git clone https://github.com/tejes49/indic-old-font-fixer
cd indic-old-font-fixer
pip install -r requirements.txt

python fix.py --text "jkpo;ehL muR Notice No. 14"
python fix.py old.pdf -o fixed.txt
```

The model (3.6 MB) is downloaded from Hugging Face the first time. No GPU is needed.

In Python:

```python
from huggingface_hub import snapshot_download
from fontfix import FontFixer

fixer = FontFixer(snapshot_download("tejes49/indic-old-font-fixer"))
print(fixer.fix("jkpo;ehL muR Notice No. 14"))
print(fixer.explain("jkpo;ehL muR Notice No. 14"))   # the font found for each word, and how sure the model is
```

## How it works

1. A small network (890,000 parameters) reads the characters and scores each word: is it English, or which old font was it typed in?
2. All old-font words in one line vote for one font.
3. A fixed table for that font does the conversion. The model never writes text itself, so it cannot make up words.

There was no labelled data for this, so the training lines were made by typing ordinary Tamil and Hindi text again in the old fonts, mixed with English.

**Fonts:** bamini, vanavil, webulagam, tam, tab, tscii, shreelipi, dinamani, softview, dinathanthy, oldvikatan, boomi, anjal, anu, indica, indoweb (Tamil) and krutidev (Hindi). Close copies of a layout are joined under one name.

## Scores

Percent of whole lines fully right, on 3,500 generated lines whose text and English words were not used in training. "Rules" are hand-written rules made for this comparison, not another published tool.

| Lines | Rules | Model |
|---|---|---|
| Old font only | 78.2 | **98.2** |
| Old font mixed with English | 64.8 | **96.0** |
| One or two old-font words | 84.4 | **95.4** |
| English only | 94.6 | **99.6** |
| Tanglish | 97.6 | **100.0** |
| Normal Tamil or Hindi | 98.8 | **100.0** |
| One ordinary word | 98.4 | **99.8** |

The [model page](https://huggingface.co/tejes49/indic-old-font-fixer) has the scores per word.

## Limits

- The scores are on generated lines. Real PDFs can break words apart or lose letters, so expect more mistakes there.
- Only Bamini, TAM and Kruti Dev were checked on lines from real PDFs. The other fonts still need that check.
- Short words that look like English can be missed.
- Fonts that are not in the list are not supported, and their text may be converted wrongly.
- In Kruti Dev text, curly quotes can stand for श or ष. The spelling is picked from a Hindi word list, so rare words and names can still get the wrong one.
- Scanned pages have no text to fix. They need OCR.
- Read the result before you use it for anything official.

Found a line that comes out wrong? Please open an issue with the copied text and what it should say.

## Train it yourself

Open `training/Old_Font_Fixer.ipynb` in Google Colab. The free version is enough. It downloads the text, builds the tables, trains, scores and can upload the result to your own Hugging Face account. The `.py` files next to it are the same ones the notebook writes, for easier reading.

## What is here

| Path | What it is |
|---|---|
| `fontfix.py` | The library |
| `fix.py` | Command line tool for text and PDF files |
| `training/` | The Colab notebook and its code |
| `demo/` | The browser demo. It also needs the model files and the `krutidev_unicode` package next to it, which the last step of the notebook adds |
| `tests/` | `python -m pytest tests` |

## Sources and licence

Code and model: Apache 2.0. Test set: CC BY-SA 4.0.

- Tamil font tables: [open-tamil](https://github.com/Ezhil-Language-Foundation/open-tamil) (MIT), with a few gaps filled
- Kruti Dev: [krutidev-unicode](https://pypi.org/project/krutidev-unicode/) (MIT)
- Training text: Tamil Wikisource (via KaniyamFoundation/open_tamil_texts), Mozilla, ethereum.org, opensource.guide and Kubernetes translations, christos-c/bible-corpus
- English words: FrequencyWords and NameDatabases
