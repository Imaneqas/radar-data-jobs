import json

import pytest

from radar.anonymisation import MASK, anonymize, mask_text


@pytest.mark.parametrize(
    "contact",
    [
        "anna@example.com",
        "anna.b+jobb@mail.example.se",
        "anna (at) example.com",
        "070-123 45 67",
        "08-123 456 78",
        "+46 70 123 45 67",
        "+46 (0)70-123 45 67",
        "0046701234567",
    ],
)
def test_contact_details_are_masked(contact):
    assert mask_text(f"Kontakt: {contact}.").startswith(f"Kontakt: {MASK}")


@pytest.mark.parametrize(
    "text", ["Sista dag 2027-01-31", "Lön 45 000 - 55 000 kr", "ref 2026-014684", "0-5 years"]
)
def test_other_numbers_are_kept(text):
    assert mask_text(text) == text


def test_ad_keeps_its_content_but_no_personal_data(page):
    ad = anonymize(page["hits"][0])
    stored = json.dumps(ad, ensure_ascii=False)
    for secret in ("@", "Exempelsson", "123 45 67", "123 456 78", "application_contacts"):
        assert secret not in stored
    assert ad["id"] == "90000001"
    assert ad["webpage_url"].endswith("/90000001")
    assert "2027-01-31" in ad["description"]["text"]
