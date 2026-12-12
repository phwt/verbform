# VerbForm: German Anki Card Generator

**VerbForm** is a Python tool that extracts data from [verbformen.de](https://www.verbformen.de) to automatically create German flashcards in Anki. It supports verbs, nouns, adverbs, and adjectives, complete with audio and customizable templates.

![VerbForm Banner](verbform.gif)

## Prerequisites

  * Python 3.8+
  * Anki Desktop

## Installation

```bash
git clone https://github.com/kmoragap/verbform.git
cd verbform
pip install -r requirements.txt
```

## Configuration

Before running the script, edit `config.py` to match your system settings.

### Required Variables

| Variable | Description |
| :--- | :--- |
| `ANKI_COLLECTION_PATH` | Path to your `.anki2` collection file. |
| `ANKI_MEDIA_PATH` | Path to your Anki media folder. |
| `DECK_NAME` | Target deck name. If it does not exist, it will be created. |
| `MODEL_NAME` | Anki note type used for generated entries. Defaults to `VerbForm`; the tool creates it if missing. |
| `LANGUAGE` | Target language code for translations (e.g., `'en'`, `'es'`, `'fr'`). |

> **Note:** Consult the [Anki Manual](https://docs.ankiweb.net/files.html) to locate your file paths.

## Usage

**Important:** Close Anki before running these commands to avoid database locks.

### Automatic lookup

Without a type flag, VerbForm searches for each word and creates entries for every exact verb, noun, adjective, or adverb match. Noun inflections are resolved to their dictionary forms, so a plural such as `Zutaten` creates an entry for `die Zutat`. This lets you mix word types in one run.

```bash
# One word
python main.py Haus

# Mixed words and types
python main.py arbeiten Flugzeug ganz gern
```

### Explicit lookup

Use a type flag to restrict lookup to one category.

```bash
# Verb
python main.py --verb arbeiten

# Noun
python main.py --noun Buch

# Adjective
python main.py --adjective ganz

# Adverb
python main.py --adverb gern
```

If a word has exact matches in multiple categories, automatic lookup creates an entry for each matching category. Explicit lookup only uses the requested category.

### Advanced Flags

  * `--no-wait`: Skips the prompt to press Enter after closing Anki.
  * `--cloze`: Generates cloze deletion cards based on the word type:
      * **Verbs:** Clozes for 3rd person Präsens, 3rd person Präteritum, and Past Participle.
      * **Nouns:** Clozes for Article (der/die/das), Genitive case, and Plural form.

**Example:**

```bash
python main.py --noun Buch --cloze
```

## Anki note type

The `VerbForm` note type stores scraped values in separate snake_case fields and defines translation-to-German and German-to-translation card templates. Each note creates both cards by default; choose either or both card templates in Anki when studying. The translation fields use the language selected by `LANGUAGE`. If you set `MODEL_NAME` to another note type, it must include the VerbForm fields and two card templates.

The note fields include `full_translation`, `base_translation`, `german`, `base_german`, `cefr_level`, `article`, `genitive`, `plural`, `conjugations`, `source_url`, audio, definitions, and examples. Noun endings from Verbformen are split into full `genitive` and `plural` forms; the raw combined declension is not stored separately. `german` is the note type's sort field. CEFR levels are read from Verbformen search results and shown on the card back when available. The back of each card links to the scraped entry page. The first audio clip uses Anki's autoplay; a second clip is available through a manual audio control. Edit card layouts in Anki's **Manage Note Types** screen; the scraper stores data only, not rendered card HTML.

Generated notes are tagged by word type (for example, `VerbForm::verb`) and by CEFR level when available (for example, `VerbForm::A1`).

## Customization
![Card Design](https://preview.redd.it/i-made-a-small-python-tool-for-creating-german-verb-anki-v0-v5br28smbi4e1.png?width=1504&format=png&auto=webp&s=976c1ad505d3b4e3114c30689d172a22ec425574)
  * **Logic:** Edit `config.py` to change language settings.
  * **Design:** Edit the card HTML in `templates/*.html` and styling in `templates/card.css`. Field mapping stays in `templates/card_template.py`; collection-specific changes can also be made in Anki's **Manage Note Types** screen.

## Contributing

Contributions are welcome. Please report issues or submit pull requests via the GitHub repository.

-----

### Quick Links

  * [Report Issues](https://github.com/kmoragap/verbform/issues)
  * [Pull Requests](https://github.com/kmoragap/verbform/pulls)
