from anki.collection import Collection
from templates.card_template import (
    CARD_CSS,
    CARD_TEMPLATES,
    FIELD_NAMES,
    build_cloze_extra,
    build_note_fields,
    build_noun_cloze_text,
    build_verb_cloze_text,
)

TAG_PREFIX = "VerbForm"
CEFR_LEVELS = {"A1", "A2", "B1", "B2", "C1", "C2"}


def _add_note_tags(note, data):
    note.add_tag(f"{TAG_PREFIX}::{data['type']}")

    cefr_level = data.get("cefr_level", "").strip().upper()
    if cefr_level in CEFR_LEVELS:
        note.add_tag(f"{TAG_PREFIX}::CEFR::{cefr_level}")


def _get_or_create_model(col, model_name):
    model = col.models.by_name(model_name)
    if model:
        field_names = col.models.field_names(model)
        missing_fields = set(FIELD_NAMES) - set(field_names)
        if missing_fields or len(model["tmpls"]) < 2:
            missing = ", ".join(sorted(missing_fields))
            detail = f" Missing fields: {missing}." if missing else ""
            raise ValueError(
                f"Anki note type '{model_name}' must have the VerbForm fields "
                f"and two card templates.{detail}"
            )

        german_sort_index = field_names.index("german")
        if model["sortf"] != german_sort_index:
            col.models.set_sort_index(model, german_sort_index)
            col.models.save(model)
        return model

    model = col.models.new(model_name)
    for field_name in FIELD_NAMES:
        col.models.add_field(model, col.models.new_field(field_name))
    col.models.set_sort_index(model, FIELD_NAMES.index("german"))

    for template_definition in CARD_TEMPLATES:
        template = col.models.new_template(template_definition["name"])
        template["qfmt"] = template_definition["qfmt"]
        template["afmt"] = template_definition["afmt"]
        col.models.add_template(model, template)

    model["css"] = CARD_CSS
    col.models.add(model)
    return col.models.by_name(model_name)


def _add_verbform_note(col, model, deck_id, data, config):
    note = col.new_note(model)
    for field_name, value in build_note_fields(
        data, create_reverse=config.CREATE_REVERSE
    ).items():
        note[field_name] = value

    _add_note_tags(note, data)
    col.add_note(note, deck_id)


def _add_cloze_note(col, deck_id, data):
    if data["type"] not in {"verb", "noun"}:
        return

    model = col.models.by_name("Cloze")
    if not model:
        print("Error: Model 'Cloze' not found.")
        return

    field_names = set(col.models.field_names(model))
    if not {"Text", "Back Extra"}.issubset(field_names):
        raise ValueError("Anki's Cloze note type must include Text and Back Extra.")

    note = col.new_note(model)
    if data["type"] == "verb":
        note["Text"] = build_verb_cloze_text(data)
    else:
        note["Text"] = build_noun_cloze_text(data)
    note["Back Extra"] = build_cloze_extra(data, data["type"])
    _add_note_tags(note, data)
    col.add_note(note, deck_id)


def add_card_to_anki(data, config):
    col = Collection(config.ANKI_COLLECTION_PATH)
    try:
        deck_id = col.decks.id(config.DECK_NAME)
        col.decks.select(deck_id)
        model = _get_or_create_model(col, config.MODEL_NAME)

        _add_verbform_note(col, model, deck_id, data, config)
        if config.CREATE_CLOZE:
            _add_cloze_note(col, deck_id, data)
    finally:
        col.close()
