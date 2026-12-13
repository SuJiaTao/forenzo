import unicodedata

from forenzo.core.directory.constants import COMBINING_CATEGORY_PREFIX, GLYPH_CATEGORY_PREFIXES, GLYPH_SKIPPED_LABELS
from forenzo.core.directory.model import RelayUrl


def pick_relay_glyph(name: str | None, url: RelayUrl) -> str | None:
    if name and (glyph := _find_first_glyph(name)):
        return glyph
    host = url.split("://", 1)[-1].split("/", 1)[0].split(":", 1)[0]
    labels = host.split(".")
    candidates = labels[:-1] if len(labels) > 1 else labels
    for label in [label for label in candidates if label not in GLYPH_SKIPPED_LABELS] + candidates:
        if glyph := _find_first_glyph(label):
            return glyph
    return None


def _find_first_glyph(text: str) -> str | None:
    for index, character in enumerate(text):
        if unicodedata.category(character).startswith(GLYPH_CATEGORY_PREFIXES):
            end = index + 1
            while end < len(text) and unicodedata.category(text[end]).startswith(COMBINING_CATEGORY_PREFIX):
                end += 1
            return text[index:end]
    return None
