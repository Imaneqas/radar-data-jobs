"""Removes contact details before anything is written to disk."""

import re
from typing import Any

MASK = "[masqué]"

CONTACT_KEYS = {"application_contacts", "email", "phone_number", "telephone"}

# Identifiers, dates and links contain digit runs that are not phone numbers.
NOT_FREE_TEXT = re.compile(r"(^|_)(id|url|date|deadline|number|code|timestamp|postcode)$")

EMAIL = re.compile(
    r"""[^\s<>"'(),;:]*(?:@|&\#64;|%40)[^\s<>"'(),;]*"""
    r"""|[\w.+-]+\s?[\[(]\s?(?:at|snabel-?a)\s?[\])]\s?[\w.-]+""",
    re.IGNORECASE | re.VERBOSE,
)
# International (+46 ...) or national (0xx-...) numbers of at least 8 digits.
PHONE = re.compile(r"(?<![\w.,/-])(?:\+|00|0(?=[1-9]))(?:[\s()/.\-\u2010-\u2015]*\d){7,14}(?!\w)")


def mask_text(text: str, names: list[str] | None = None) -> str:
    for name in names or []:
        text = re.sub(re.escape(name), MASK, text, flags=re.IGNORECASE)
    return PHONE.sub(MASK, EMAIL.sub(MASK, text))


def contact_names(ad: dict[str, Any]) -> list[str]:
    """Full names listed as contacts, so they can be masked in the ad text too."""
    names = [(c.get("name") or "").strip() for c in ad.get("application_contacts") or []]
    return [name for name in names if " " in name]


def anonymize(ad: dict[str, Any]) -> dict[str, Any]:
    names = contact_names(ad)

    def clean(value: Any, key: str = "") -> Any:
        if isinstance(value, dict):
            return {k: clean(v, k) for k, v in value.items() if k not in CONTACT_KEYS}
        if isinstance(value, list):
            return [clean(item, key) for item in value]
        if isinstance(value, str):
            return EMAIL.sub(MASK, value) if NOT_FREE_TEXT.search(key) else mask_text(value, names)
        return value

    return clean(ad)
