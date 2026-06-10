"""
Tests for dialogue state machine and eligibility matcher.
Run with: pytest tests/ -v
"""

import pytest
from app.dialogue import handle_message
from app.session_store import delete_session
from app.matcher import match_schemes
from app.conversation import UserProfile, Language


PHONE = "+91TEST9999"


@pytest.fixture(autouse=True)
def reset_session():
    """Fresh session before each test."""
    delete_session(PHONE)
    yield
    delete_session(PHONE)


# ─── Full Flow Tests ──────────────────────────────────────────────────────────

def test_welcome_message():
    reply = handle_message(PHONE, "START")
    assert "1" in reply and "2" in reply and "3" in reply  # language menu


def test_hindi_flow_farmer_bpl():
    """Farmer + BPL + rural in Hindi should match PM-KISAN and PMAY-Gramin."""
    handle_message(PHONE, "START")   # welcome
    handle_message(PHONE, "2")       # Hindi
    handle_message(PHONE, "1")       # farmer
    handle_message(PHONE, "1")       # income < 5000
    handle_message(PHONE, "1")       # has BPL card
    handle_message(PHONE, "1")       # male
    reply = handle_message(PHONE, "1")  # rural → triggers results

    assert "पीएम किसान" in reply or "PM-KISAN" in reply or "किसान" in reply


def test_tamil_flow_labour():
    """Labour + rural in Tamil should match MGNREGA."""
    handle_message(PHONE, "START")
    handle_message(PHONE, "3")   # Tamil
    handle_message(PHONE, "2")   # labour
    handle_message(PHONE, "1")   # income < 5000
    handle_message(PHONE, "2")   # no BPL
    handle_message(PHONE, "1")   # male
    reply = handle_message(PHONE, "1")  # rural

    assert "மகாத்மா" in reply or "MGNREGA" in reply or "வேலை" in reply


def test_english_female_gets_ujjwala():
    """Female + BPL + rural in English should see Ujjwala."""
    handle_message(PHONE, "START")
    handle_message(PHONE, "1")   # English
    handle_message(PHONE, "5")   # other occupation
    handle_message(PHONE, "1")   # income < 5000
    handle_message(PHONE, "1")   # has BPL
    handle_message(PHONE, "2")   # female
    reply = handle_message(PHONE, "1")  # rural

    assert "Ujjwala" in reply or "LPG" in reply


def test_document_checklist_retrieval():
    """After seeing results, replying '1' should return document list."""
    handle_message(PHONE, "START")
    handle_message(PHONE, "1")   # English
    handle_message(PHONE, "1")   # farmer
    handle_message(PHONE, "1")   # low income
    handle_message(PHONE, "1")   # has BPL
    handle_message(PHONE, "1")   # male
    handle_message(PHONE, "1")   # rural → results
    reply = handle_message(PHONE, "1")  # ask for scheme 1 docs

    assert "Aadhaar" in reply or "document" in reply.lower() or "Documents" in reply


def test_reset_mid_conversation():
    """Sending START mid-conversation should restart."""
    handle_message(PHONE, "START")
    handle_message(PHONE, "2")   # Hindi
    reply = handle_message(PHONE, "START")  # reset

    assert "1" in reply and "2" in reply  # welcome menu again


def test_invalid_input_reprompts():
    """Invalid input should re-send the same prompt."""
    handle_message(PHONE, "START")
    r1 = handle_message(PHONE, "9")   # invalid language choice
    r2 = handle_message(PHONE, "abc") # another invalid
    assert r1 == r2  # same welcome re-prompt


# ─── Matcher Unit Tests ───────────────────────────────────────────────────────

def test_farmer_matches_pm_kisan():
    profile = UserProfile(
        occupation="farmer",
        monthly_income=4000,
        has_bpl_card=False,
        gender="male",
        is_rural=True,
        language=Language.ENGLISH,
    )
    ids = [s["id"] for s in match_schemes(profile)]
    assert "pm_kisan" in ids


def test_female_bpl_matches_ujjwala():
    profile = UserProfile(
        occupation="labour",
        monthly_income=3000,
        has_bpl_card=True,
        gender="female",
        is_rural=True,
        language=Language.HINDI,
    )
    ids = [s["id"] for s in match_schemes(profile)]
    assert "ujjwala" in ids


def test_high_income_no_ayushman():
    profile = UserProfile(
        occupation="small_business",
        monthly_income=30000,
        has_bpl_card=False,
        gender="male",
        is_rural=False,
        language=Language.ENGLISH,
    )
    ids = [s["id"] for s in match_schemes(profile)]
    assert "ayushman_bharat" not in ids


def test_urban_no_nrega():
    profile = UserProfile(
        occupation="labour",
        monthly_income=5000,
        has_bpl_card=False,
        gender="male",
        is_rural=False,
        language=Language.ENGLISH,
    )
    ids = [s["id"] for s in match_schemes(profile)]
    assert "nrega" not in ids
