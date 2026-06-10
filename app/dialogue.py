"""
Dialogue handler: processes each incoming SMS and returns the next reply.
Drives the state machine defined in conversation.py.
"""

from app.conversation import (
    ConvSession, ConvState, Language, UserProfile,
    PROMPTS, INCOME_MAP, OCCUPATION_MAP, GENDER_MAP,
)
from app.matcher import match_schemes, format_results, format_documents
from app.session_store import get_session, save_session, delete_session


def _lang(session: ConvSession) -> Language:
    return session.profile.language or Language.ENGLISH


def _prompt(key: str, session: ConvSession) -> str:
    return PROMPTS[key][_lang(session)]


def handle_message(phone: str, body: str) -> str:
    """
    Main entry point. Takes phone number + raw SMS body.
    Returns the reply string to send back.
    """
    text = body.strip()

    # Global reset keyword
    if text.upper() in ("START", "RESET", "HI", "HELLO", "HELP"):
        delete_session(phone)

    session = get_session(phone)
    if session is None:
        session = ConvSession(phone=phone)

    session.turn_count += 1
    reply = _route(session, text)
    save_session(session)
    return reply


def _route(session: ConvSession, text: str) -> str:
    state = session.state

    # ── WELCOME ───────────────────────────────────────────────────────────────
    if state == ConvState.WELCOME:
        session.state = ConvState.ASK_LANGUAGE
        return PROMPTS["welcome"][Language.ENGLISH]

    # ── LANGUAGE SELECTION ────────────────────────────────────────────────────
    if state == ConvState.ASK_LANGUAGE:
        lang_map = {"1": Language.ENGLISH, "2": Language.HINDI, "3": Language.TAMIL}
        if text in lang_map:
            session.profile.language = lang_map[text]
            session.state = ConvState.ASK_OCCUPATION
            return _prompt("ask_occupation", session)
        return PROMPTS["welcome"][Language.ENGLISH]  # re-prompt

    # ── OCCUPATION ────────────────────────────────────────────────────────────
    if state == ConvState.ASK_OCCUPATION:
        if text in OCCUPATION_MAP:
            session.profile.occupation = OCCUPATION_MAP[text]
            session.state = ConvState.ASK_INCOME
            return _prompt("ask_income", session)
        return _prompt("ask_occupation", session)

    # ── INCOME ────────────────────────────────────────────────────────────────
    if state == ConvState.ASK_INCOME:
        if text in INCOME_MAP:
            session.profile.monthly_income = INCOME_MAP[text]
            session.state = ConvState.ASK_BPL
            return _prompt("ask_bpl", session)
        return _prompt("ask_income", session)

    # ── BPL ───────────────────────────────────────────────────────────────────
    if state == ConvState.ASK_BPL:
        if text == "1":
            session.profile.has_bpl_card = True
        elif text in ("2", "3"):
            session.profile.has_bpl_card = False
        else:
            return _prompt("ask_bpl", session)
        session.state = ConvState.ASK_GENDER
        return _prompt("ask_gender", session)

    # ── GENDER ────────────────────────────────────────────────────────────────
    if state == ConvState.ASK_GENDER:
        if text in GENDER_MAP:
            session.profile.gender = GENDER_MAP[text]
            session.state = ConvState.ASK_RURAL
            return _prompt("ask_rural", session)
        return _prompt("ask_gender", session)

    # ── RURAL ─────────────────────────────────────────────────────────────────
    if state == ConvState.ASK_RURAL:
        if text == "1":
            session.profile.is_rural = True
        elif text == "2":
            session.profile.is_rural = False
        else:
            return _prompt("ask_rural", session)

        # Run eligibility matching
        matches = match_schemes(session.profile)
        session.profile.matched_schemes = [s["id"] for s in matches]
        session.state = ConvState.SHOW_RESULTS

        if not matches:
            session.state = ConvState.DONE
            return _prompt("no_schemes", session)

        results_text = format_results(matches, _lang(session))
        follow_up = _prompt("ask_more_docs", session)
        return results_text + "\n\n" + follow_up

    # ── SHOW DOCUMENTS ────────────────────────────────────────────────────────
    if state == ConvState.SHOW_RESULTS:
        if text.upper() == "DONE":
            session.state = ConvState.DONE
            return _prompt("goodbye", session)

        # Load schemes to get full data
        from app.matcher import load_schemes
        all_schemes = {s["id"]: s for s in load_schemes()}

        try:
            idx = int(text) - 1
            scheme_id = session.profile.matched_schemes[idx]
            scheme = all_schemes.get(scheme_id)
            if scheme:
                session.profile.selected_scheme_id = scheme_id
                doc_text = format_documents(scheme, _lang(session))
                follow_up = _prompt("ask_more_docs", session)
                return doc_text + "\n\n" + follow_up
        except (ValueError, IndexError):
            pass

        return _prompt("ask_more_docs", session)

    # ── DONE ──────────────────────────────────────────────────────────────────
    if state == ConvState.DONE:
        delete_session(session.phone)
        return _prompt("goodbye", session)

    return _prompt("welcome", session)
