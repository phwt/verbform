import re
from pathlib import Path
from urllib.parse import quote


FIELD_NAMES = [
    "full_translation",
    "base_translation",
    "german",
    "base_german",
    "word_type",
    "cefr_level",
    "article",
    "genitive",
    "plural",
    "conjugations",
    "audio",
    "secondary_audio",
    "secondary_audio_reference",
    "definition",
    "example_german",
    "example_translation",
    "source_url",
]

_TEMPLATE_DIR = Path(__file__).resolve().parent


def _read_template(filename):
    return (_TEMPLATE_DIR / filename).read_text(encoding="utf-8")

CARD_TEMPLATES = [
    {
        "name": "Translation to German",
        "qfmt": _read_template("card1-translation-to-german-front.html"),
        "afmt": _read_template("card-back.html"),
    },
    {
        "name": "German to Translation",
        "qfmt": _read_template("card2-german-to-translation-front.html"),
        "afmt": _read_template("card-back.html"),
    },
]

CARD_CSS = _read_template("card.css")

_WORD_KEYS = {
    "verb": "verb",
    "noun": "noun",
    "adverb": "adverb",
    "adjective": "adjective",
}
_TRANSLATION_KEYS = {
    "verb": "translation",
    "noun": "translation_noun",
    "adverb": "translation_adverb",
    "adjective": "translation_adjective",
}
_DEFINITION_KEYS = {
    "verb": "definition",
    "noun": "definition_noun",
    "adverb": "definition_adverb",
    "adjective": "definition_adjective",
}
_EXAMPLE_KEYS = {
    "verb": ("example", "example_translation"),
    "noun": ("example_noun", "example_noun_translation"),
    "adverb": ("example_adverb", "example_adverb_translation"),
    "adjective": ("example_adjective", "example_adjective_translation"),
}
_AUDIO_KEYS = (
    "audio_infinitive",
    "audio_conjugations",
    "audio_noun",
    "audio_stem",
    "audio_adjective",
)
_SOUND_TAG_RE = re.compile(r"\[sound:[^\]]+\]")


def build_note_fields(data):
    word_type = data["type"]
    german = data.get(_WORD_KEYS[word_type], "")
    english = data.get(_TRANSLATION_KEYS[word_type], "")
    example_german_key, example_english_key = _EXAMPLE_KEYS[word_type]
    article, base_german = _split_article(german) if word_type == "noun" else ("", "")
    genitive, plural = _split_declension(data.get("stem", ""), article)
    audio_clips = [
        sound_tag
        for key in _AUDIO_KEYS
        for sound_tag in _SOUND_TAG_RE.findall(data.get(key, ""))
    ]
    if len(audio_clips) > 2:
        raise ValueError("VerbForm cards support at most two audio clips per entry.")
    secondary_audio = audio_clips[1] if len(audio_clips) > 1 else ""

    return {
        "full_translation": english,
        "base_translation": english.split(",", 1)[0].strip(),
        "german": german,
        "base_german": base_german,
        "word_type": word_type,
        "cefr_level": data.get("cefr_level", ""),
        "article": article,
        "genitive": genitive,
        "plural": plural,
        "conjugations": data.get("conjugations", ""),
        "audio": audio_clips[0] if audio_clips else "",
        "secondary_audio": _sound_filename(secondary_audio),
        "secondary_audio_reference": secondary_audio,
        "definition": data.get(_DEFINITION_KEYS[word_type], ""),
        "example_german": data.get(example_german_key, ""),
        "example_translation": data.get(example_english_key, ""),
        "source_url": data.get("source_url", ""),
    }


def build_verb_cloze_text(data):
    conjugations = data.get("conjugations", "").split()
    if "·" in data.get("verb", ""):
        present = " ".join(conjugations[0:2])
        past = " ".join(conjugations[3:5])
        auxiliary, participle = conjugations[6:8]
    else:
        present, past, auxiliary, participle = (
            conjugations[0],
            conjugations[2],
            conjugations[4],
            conjugations[5],
        )

    return (
        f"{data.get('verb', '').replace('·', '')}\n"
        f"{data.get('translation', '')}\n"
        f"{{{{c1::Es {present}::Präsens}}}} | "
        f"{{{{c2::Es {past}::Präteritum}}}} | "
        f"{{{{c3::Es {auxiliary} {participle}::Partzip}}}}"
    )


def build_noun_cloze_text(data):
    article, word = _split_article(data.get("noun", ""))
    genitive, plural = _split_declension(data.get("stem", ""), article)
    genitive_article = "der" if article == "die" else "des"
    genitive_form = _without_declension_article(genitive)
    plural_form = _without_declension_article(plural)

    return (
        f"{{{{c1::{article}::der/die/das}}}} {word}\n"
        f"{data.get('translation_noun', '')}\n"
        f"{{{{c2::{genitive_article} {genitive_form}::genitive}}}} "
        f"{{{{c3::die {plural_form}::plural}}}}"
    )


def build_cloze_extra(data, word_type):
    _, example_translation_key = _EXAMPLE_KEYS[word_type]
    example_key, _ = _EXAMPLE_KEYS[word_type]
    values = (
        data.get(_DEFINITION_KEYS[word_type], ""),
        data.get(example_key, ""),
        data.get(example_translation_key, ""),
    )
    return "\n".join(value for value in values if value)


def _split_article(noun):
    first, separator, remainder = noun.partition(" ")
    if first in {"der", "die", "das"} and separator:
        return first, remainder
    return "", noun


def _split_declension(stem, article=""):
    if not stem:
        return "", ""

    forms = [
        form.strip()
        for form in re.split(r"\s*[·,]\s*", stem)
        if form.strip()
    ]
    genitive_form = _valid_declension_form(forms[0]) if forms else ""
    plural_form = _valid_declension_form(forms[1]) if len(forms) > 1 else ""
    genitive_article = "der" if article == "die" else "des"

    return (
        _with_declension_article(genitive_form, genitive_article),
        _with_declension_article(plural_form, "die"),
    )


def _valid_declension_form(form):
    return "" if form in {"-", "–", "—"} else form


def _with_declension_article(form, article):
    if not form or re.match(r"^(der|die|das|des)\s", form, re.IGNORECASE):
        return form
    return f"{article} {form}"


def _without_declension_article(form):
    return re.sub(r"^(der|die|das|des)\s+", "", form, flags=re.IGNORECASE)


def _sound_filename(sound):
    if not sound:
        return ""
    prefix = "[sound:"
    if not sound.startswith(prefix) or not sound.endswith("]"):
        raise ValueError(f"Invalid Anki audio reference: {sound!r}")
    return quote(sound[len(prefix):-1], safe="")
