import re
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
    "enable_reverse",
]

CEFR_FIELD_TEMPLATE = (
    "{{#cefr_level}}<div class=\"panel\"><div class=\"label\">CEFR level</div>"
    "{{cefr_level}}</div>{{/cefr_level}}"
)

_ANSWER_DETAILS = (
    "\n"
    + CEFR_FIELD_TEMPLATE
    + """
{{#article}}<div class="panel"><div class="label">Article</div>{{article}}</div>{{/article}}
{{#base_german}}<div class="panel"><div class="label">Base German</div>{{base_german}}</div>{{/base_german}}
{{#genitive}}<div class="panel"><div class="label">Genitive</div>{{genitive}}</div>{{/genitive}}
{{#plural}}<div class="panel"><div class="label">Plural</div>{{plural}}</div>{{/plural}}
{{#conjugations}}<div class="panel"><div class="label">Conjugations</div>{{conjugations}}</div>{{/conjugations}}
{{#definition}}<details class="panel"><summary>View definition</summary><div class="detail-content">{{definition}}</div></details>{{/definition}}
{{#example_german}}<div class="panel"><div class="label">Example</div><div class="example-german">{{example_german}}</div>{{#example_translation}}<div class="example-english">{{example_translation}}</div>{{/example_translation}}</div>{{/example_german}}
"""
)

_MANUAL_AUDIO_TEMPLATE = """
{{#secondary_audio}}<div class="manual-audio"><audio controls preload="none" src="{{secondary_audio}}"></audio></div>{{/secondary_audio}}
"""

CARD_TEMPLATES = [
    {
        "name": "Translation to German",
        "qfmt": """
<div class="card-shell">
{{#word_type}}<div class="word-type">{{word_type}}</div>{{/word_type}}
<div class="prompt">{{full_translation}}</div>
{{#base_translation}}<div class="subtle">{{base_translation}}</div>{{/base_translation}}
</div>
""",
        "afmt": """
{{FrontSide}}
<hr id="answer">
<div class="answer-shell">
<div class="word">{{german}}</div>
{{#audio}}<div class="audio">{{audio}}</div>{{/audio}}
"""
        + _MANUAL_AUDIO_TEMPLATE
        + _ANSWER_DETAILS
        + """
</div>
""",
    },
    {
        "name": "German to Translation",
        "qfmt": """
{{#enable_reverse}}
<div class="card-shell">
{{#word_type}}<div class="word-type">{{word_type}}</div>{{/word_type}}
<div class="word">{{german}}</div>
{{#audio}}<div class="audio">{{audio}}</div>{{/audio}}
"""
        + _MANUAL_AUDIO_TEMPLATE
        + """
</div>
{{/enable_reverse}}
""",
        "afmt": """
{{#enable_reverse}}
{{FrontSide}}
<hr id="answer">
<div class="answer-shell">
<div class="prompt">{{full_translation}}</div>
{{#base_translation}}<div class="subtle">{{base_translation}}</div>{{/base_translation}}
"""
        + _ANSWER_DETAILS
        + """
</div>
{{/enable_reverse}}
""",
    },
]

CARD_CSS = """
.card {
    background: #0f0f0f;
    color: #f0f0f0;
    font-family: Arial, sans-serif;
    font-size: 18px;
    line-height: 1.6;
    text-align: center;
}
.card-shell, .answer-shell {
    box-sizing: border-box;
    margin: 0 auto;
    max-width: 720px;
    padding: 16px;
}
.prompt, .word {
    color: #b4a4de;
    font-size: 1.55em;
    margin: 20px 0;
}
.word-type, .label, .subtle {
    color: #6c6f93;
    font-size: 0.9em;
}
.word-type {
    letter-spacing: 0.08em;
    text-transform: uppercase;
}
.panel {
    background: #191919;
    border-radius: 8px;
    margin: 12px 0;
    padding: 12px 16px;
    text-align: left;
}
.label {
    margin-bottom: 4px;
}
.audio {
    margin: 12px 0;
}
.manual-audio audio {
    display: block;
    margin: 12px auto;
    max-width: 100%;
}
details summary {
    color: #7f9cba;
    cursor: pointer;
}
.detail-content {
    padding-top: 10px;
}
.example-english {
    color: #7f9cba;
    margin-top: 6px;
}
hr#answer {
    border: 0;
    border-top: 1px solid #343434;
    margin: 20px auto;
    max-width: 680px;
}
"""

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


def build_note_fields(data, create_reverse=False):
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
        "enable_reverse": "yes" if create_reverse else "",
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
