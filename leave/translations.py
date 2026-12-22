import json
from pathlib import Path

FOLDER = Path(__file__).parent / "lang"

TEXT = {
    "en": json.loads((FOLDER / "en.json").read_text(encoding="utf-8")),
    "ar": json.loads((FOLDER / "ar.json").read_text(encoding="utf-8")),
}


def translate(key, lang):
    return TEXT[lang][key]