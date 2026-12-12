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
    "source_url",
]

_ENTRY_HEADING = """
<div class="entry-meta">
{{#cefr_level}}<span>{{cefr_level}}</span><span class="meta-separator">·</span>{{/cefr_level}}
<span>{{word_type}}</span>
</div>
<div class="entry-word">
{{#base_german}}{{#article}}<span class="article">{{article}}</span> {{/article}}<span class="lemma">{{base_german}}</span>{{/base_german}}
{{^base_german}}<span class="lemma">{{german}}</span>{{/base_german}}
{{#audio}}<span class="audio">{{audio}}</span>{{/audio}}
</div>
"""

_ENTRY_DETAILS = """
{{#conjugations}}<div class="forms">{{conjugations}}</div>{{/conjugations}}
{{#genitive}}<div class="forms">{{genitive}}{{#plural}} <span class="forms-separator">·</span> <span class="plural-form">{{plural}}</span>{{/plural}}</div>{{/genitive}}
{{^genitive}}{{#plural}}<div class="forms"><span class="plural-form">{{plural}}</span></div>{{/plural}}{{/genitive}}
{{#secondary_audio}}<div class="manual-audio"><audio controls preload="none" src="{{secondary_audio}}"></audio></div>{{/secondary_audio}}
"""

_ENTRY_CONTENT = _ENTRY_HEADING + _ENTRY_DETAILS

_ENTRY_ANSWER = """
<div class="translation">{{full_translation}}</div>
{{#definition}}<div class="definition">{{definition}}</div>{{/definition}}
{{#example_german}}
<div class="example">
<div class="example-german">» {{example_german}}</div>
{{#example_translation}}<div class="example-translation">» {{example_translation}}</div>{{/example_translation}}
</div>
{{/example_german}}
</br>
{{#source_url}}<div class="source-link"><a href="{{source_url}}" target="_blank" rel="noopener noreferrer">Verbformen</a></div>{{/source_url}}
"""

_CARD_BACK_TEMPLATE = """
<div class="verbform-card entry-card {{word_type}} {{article}}">
""" + _ENTRY_CONTENT + _ENTRY_ANSWER + """
</div>
"""

CARD_TEMPLATES = [
    {
        "name": "Translation to German",
        "qfmt": """
<div class="verbform-card question-card {{word_type}}">
<div class="entry-meta">
{{#cefr_level}}<span>{{cefr_level}}</span><span class="meta-separator">·</span>{{/cefr_level}}
<span>{{word_type}}</span>
</div>
<div class="prompt">{{full_translation}}</div>
</div>
""",
        "afmt": _CARD_BACK_TEMPLATE,
    },
    {
        "name": "German to Translation",
        "qfmt": """
<div class="verbform-card entry-card {{word_type}}">
<div class="entry-meta">
{{#cefr_level}}<span>{{cefr_level}}</span><span class="meta-separator">·</span>{{/cefr_level}}
<span>{{word_type}}</span>
</div>
<div class="entry-word">
{{#base_german}}<span class="lemma">{{base_german}}</span>{{/base_german}}
{{^base_german}}<span class="lemma">{{german}}</span>{{/base_german}}
</div>
</div>
""",
        "afmt": _CARD_BACK_TEMPLATE,
    },
]

CARD_CSS = """
.card {
    background: #303030;
    color: #e8e8e8;
    font-family: Arial, Helvetica, sans-serif;
    font-size: 17px;
    line-height: 1.45;
    text-align: center;
}
.verbform-card {
    box-sizing: border-box;
    margin: 0 auto;
    max-width: 760px;
    padding: 18px 22px 22px;
}
.question-card {
    min-height: 240px;
}
.answer-card.verbform-card {
    padding-top: 0;
}
.front-block.verbform-card {
    padding-bottom: 0;
}
.entry-meta {
    color: #999;
    font-size: 14px;
    text-align: left;
}
.meta-separator, .forms-separator {
    margin: 0 5px;
}
.entry-word {
    font-size: 36px;
    font-weight: 700;
    line-height: 1.2;
    margin: 28px 0 14px;
}
.noun.der .entry-word .lemma {
    color: #329dcc;
}
.noun.die .entry-word .lemma {
    color: #e05259;
}
.noun.das .entry-word .lemma {
    color: #66a56b;
}
.noun .entry-word .article {
    color: #e8e8e8;
}
.verb .entry-word {
    color: #e6a14a;
}
.audio {
    display: inline-block;
    font-size: 0.45em;
    margin-left: 7px;
    vertical-align: middle;
}
.forms {
    color: #e2e2e2;
    font-size: 21px;
    font-weight: 700;
    margin: 0 auto 18px;
}
.forms-separator {
    color: #aaa;
    font-weight: 400;
}
.plural-form {
    color: #d69b4d;
}
.translation {
    font-size: 19px;
    margin: 22px auto 8px;
    max-width: 680px;
}
.definition {
    color: #999;
    font-size: 15px;
    font-style: italic;
    margin: 8px auto;
    max-width: 680px;
}
.example {
    color: #aaa;
    font-size: 15px;
    margin: 8px auto 0;
    max-width: 680px;
}
.example-german {
    color: #ddd;
}
.example-translation {
    color: #aaa;
}
.question-card .prompt {
    font-size: 23px;
    margin: 62px auto 24px;
    max-width: 680px;
}
.manual-audio audio {
    display: block;
    height: 32px;
    margin: 8px auto 14px;
    max-width: 100%;
}
@media (max-width: 480px) {
    .verbform-card {
        padding: 16px 14px 20px;
    }
    .question-card {
        min-height: 220px;
    }
    .entry-word {
        font-size: 31px;
    }
    .forms {
        font-size: 19px;
    }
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
