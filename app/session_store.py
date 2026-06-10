"""
Session store for multi-turn SMS conversations.
Uses in-memory dict by default; swap for Redis in production with the
RedisSessionStore class below.
"""

import json
import time
from typing import Optional
from dataclasses import asdict

from app.conversation import ConvSession, ConvState, UserProfile, Language


# ─── In-Memory Store (dev / single-instance) ──────────────────────────────────

_sessions: dict[str, dict] = {}
_TTL_SECONDS = 3600  # sessions expire after 1 hour of inactivity


def _serialize(session: ConvSession) -> dict:
    d = asdict(session)
    d["state"] = session.state.value
    d["profile"]["language"] = session.profile.language.value if session.profile.language else None
    d["_ts"] = time.time()
    return d


def _deserialize(d: dict) -> ConvSession:
    profile_data = d["profile"]
    lang = profile_data.get("language")
    profile = UserProfile(
        language=Language(lang) if lang else None,
        occupation=profile_data.get("occupation"),
        monthly_income=profile_data.get("monthly_income"),
        has_bpl_card=profile_data.get("has_bpl_card"),
        gender=profile_data.get("gender"),
        is_rural=profile_data.get("is_rural"),
        has_girl_child=profile_data.get("has_girl_child"),
        has_bank_account=profile_data.get("has_bank_account"),
        age=profile_data.get("age"),
        matched_schemes=profile_data.get("matched_schemes", []),
        selected_scheme_id=profile_data.get("selected_scheme_id"),
    )
    return ConvSession(
        phone=d["phone"],
        state=ConvState(d["state"]),
        profile=profile,
        turn_count=d.get("turn_count", 0),
    )


def get_session(phone: str) -> Optional[ConvSession]:
    data = _sessions.get(phone)
    if not data:
        return None
    # Expire stale sessions
    if time.time() - data.get("_ts", 0) > _TTL_SECONDS:
        del _sessions[phone]
        return None
    return _deserialize(data)


def save_session(session: ConvSession) -> None:
    _sessions[session.phone] = _serialize(session)


def delete_session(phone: str) -> None:
    _sessions.pop(phone, None)


# ─── Redis Store (production) ─────────────────────────────────────────────────
# Uncomment and set REDIS_URL in .env to use this instead.

# import redis, os
# _redis = redis.from_url(os.getenv("REDIS_URL", "redis://localhost:6379"))
# _KEY_PREFIX = "wc:session:"
#
# def get_session(phone: str) -> Optional[ConvSession]:
#     raw = _redis.get(_KEY_PREFIX + phone)
#     if not raw:
#         return None
#     return _deserialize(json.loads(raw))
#
# def save_session(session: ConvSession) -> None:
#     _redis.setex(
#         _KEY_PREFIX + session.phone,
#         _TTL_SECONDS,
#         json.dumps(_serialize(session))
#     )
#
# def delete_session(phone: str) -> None:
#     _redis.delete(_KEY_PREFIX + phone)
