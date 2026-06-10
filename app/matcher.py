"""
Eligibility matching engine.
Takes a UserProfile and returns a ranked list of matching schemes.
"""

import json
from pathlib import Path
from app.conversation import UserProfile, Language

_SCHEMES_PATH = Path(__file__).parent.parent / "data" / "schemes.json"

def load_schemes() -> list[dict]:
    with open(_SCHEMES_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def match_schemes(profile: UserProfile) -> list[dict]:
    """Return list of schemes the user is likely eligible for."""
    schemes = load_schemes()
    matched = []

    for scheme in schemes:
        e = scheme["eligibility"]
        score = 0  # higher = more confident match

        # Occupation check
        occ_list = e.get("occupation", ["any"])
        if "any" in occ_list or (profile.occupation and profile.occupation in occ_list):
            score += 1
        elif profile.occupation and "any_informal" in occ_list and profile.occupation in (
            "labour", "gig_worker", "domestic_worker", "construction"
        ):
            score += 1
        else:
            if occ_list != ["any"] and "any" not in occ_list:
                continue  # hard fail

        # Income check
        income_limit = e.get("income_limit")
        if income_limit and profile.monthly_income:
            annual = profile.monthly_income * 12
            if annual > income_limit:
                continue  # hard fail

        # BPL check
        if e.get("bpl_required") and profile.has_bpl_card is False:
            continue  # hard fail
        if e.get("bpl_required") and profile.has_bpl_card:
            score += 2

        # Gender check
        scheme_gender = e.get("gender", "any")
        if scheme_gender == "female" and profile.gender != "female":
            continue
        if scheme_gender == "female" and profile.gender == "female":
            score += 1

        # Rural check
        if e.get("rural") and profile.is_rural is False:
            continue
        if e.get("rural") and profile.is_rural:
            score += 1

        # Girl child check
        if e.get("has_girl_child") and not profile.has_girl_child:
            continue

        matched.append((score, scheme))

    # Sort by score descending, return top 5
    matched.sort(key=lambda x: x[0], reverse=True)
    return [s for _, s in matched[:5]]


def format_results(schemes: list[dict], lang: Language) -> str:
    """Format matched schemes as a numbered SMS-friendly list."""
    if not schemes:
        return ""

    lang_suffix = {
        Language.ENGLISH: ("name", "description", "benefit"),
        Language.HINDI: ("name_hi", "description_hi", "benefit"),
        Language.TAMIL: ("name_ta", "description_ta", "benefit"),
    }[lang]

    headers = {
        Language.ENGLISH: "✅ You may qualify for these schemes:",
        Language.HINDI: "✅ आप इन योजनाओं के लिए पात्र हो सकते हैं:",
        Language.TAMIL: "✅ நீங்கள் இந்த திட்டங்களுக்கு தகுதியானவராக இருக்கலாம்:",
    }

    lines = [headers[lang], ""]
    for i, scheme in enumerate(schemes, 1):
        name = scheme.get(lang_suffix[0]) or scheme["name"]
        benefit = scheme[lang_suffix[2]]
        lines.append(f"{i}. {name}")
        lines.append(f"   💰 {benefit}")
        lines.append("")

    return "\n".join(lines).strip()


def format_documents(scheme: dict, lang: Language) -> str:
    """Format document checklist for a single scheme as SMS-friendly text."""
    doc_key = {
        Language.ENGLISH: "documents",
        Language.HINDI: "documents_hi",
        Language.TAMIL: "documents_ta",
    }[lang]

    name_key = {
        Language.ENGLISH: "name",
        Language.HINDI: "name_hi",
        Language.TAMIL: "name_ta",
    }[lang]

    headers = {
        Language.ENGLISH: "📋 Documents needed for",
        Language.HINDI: "📋 आवश्यक दस्तावेज़:",
        Language.TAMIL: "📋 தேவையான ஆவணங்கள்:",
    }

    footer = {
        Language.ENGLISH: f"Apply at: {scheme['apply_url']}",
        Language.HINDI: f"यहाँ आवेदन करें: {scheme['apply_url']}",
        Language.TAMIL: f"இங்கே விண்ணப்பிக்கவும்: {scheme['apply_url']}",
    }

    name = scheme.get(name_key) or scheme["name"]
    docs = scheme.get(doc_key) or scheme["documents"]

    lines = [f"{headers[lang]} {name}:", ""]
    for i, doc in enumerate(docs, 1):
        lines.append(f"{i}. {doc}")
    lines.append("")
    lines.append(footer[lang])

    return "\n".join(lines)
