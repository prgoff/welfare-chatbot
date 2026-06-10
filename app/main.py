"""
FastAPI application exposing the Twilio SMS webhook.
Also exposes a /test endpoint for local development without a phone.
"""

import os
import hmac
import hashlib
import urllib.parse
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response, Form, HTTPException
from fastapi.responses import PlainTextResponse
from twilio.twiml.messaging_response import MessagingResponse

from app.dialogue import handle_message


# ─── App Setup ────────────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    print("✅ Welfare Chatbot API started")
    yield
    print("Shutting down...")


app = FastAPI(
    title="Welfare Scheme SMS Chatbot",
    description="Multilingual (Hindi/Tamil/English) SMS chatbot for government welfare scheme discovery",
    version="1.0.0",
    lifespan=lifespan,
)


# ─── Twilio Signature Validation ─────────────────────────────────────────────

def validate_twilio_signature(request_url: str, post_params: dict, signature: str) -> bool:
    """Validate that the request genuinely comes from Twilio."""
    auth_token = os.getenv("TWILIO_AUTH_TOKEN", "")
    if not auth_token:
        return True  # Skip validation in dev mode

    # Build the string Twilio signs: URL + sorted params
    s = request_url
    for key in sorted(post_params.keys()):
        s += key + post_params[key]

    mac = hmac.new(auth_token.encode("utf-8"), s.encode("utf-8"), hashlib.sha1)
    expected = mac.digest()
    import base64
    return base64.b64encode(expected).decode("utf-8") == signature


# ─── Twilio Webhook ───────────────────────────────────────────────────────────

@app.post("/webhook/sms")
async def sms_webhook(
    request: Request,
    From: str = Form(...),
    Body: str = Form(...),
):
    """
    Twilio SMS webhook. Receives incoming messages and replies via TwiML.
    Set this URL in your Twilio phone number's Messaging webhook settings.
    """
    # Optional: validate Twilio signature
    sig = request.headers.get("X-Twilio-Signature", "")
    params = dict(await request.form())
    url = str(request.url)
    if sig and not validate_twilio_signature(url, {k: v for k, v in params.items()}, sig):
        raise HTTPException(status_code=403, detail="Invalid Twilio signature")

    phone = From.strip()
    body = Body.strip()

    reply_text = handle_message(phone, body)

    twiml = MessagingResponse()
    # Twilio SMS has a 1600-char limit; split if needed
    for chunk in _split_sms(reply_text):
        twiml.message(chunk)

    return Response(content=str(twiml), media_type="application/xml")


# ─── Local Test Endpoint ──────────────────────────────────────────────────────

@app.post("/test/sms")
async def test_sms(phone: str = "+91TEST0000", message: str = "START"):
    """
    Test the chatbot without a real Twilio number.
    POST /test/sms?phone=+91TEST&message=1
    """
    reply = handle_message(phone, message)
    return {"phone": phone, "message": message, "reply": reply}


@app.get("/test/sms")
async def test_sms_get(phone: str = "+91TEST0000", message: str = "START"):
    """Same as POST but via GET for quick browser testing."""
    reply = handle_message(phone, message)
    return {"phone": phone, "message": message, "reply": reply}


# ─── Health Check ─────────────────────────────────────────────────────────────

@app.get("/health")
async def health():
    return {"status": "ok", "service": "welfare-chatbot"}


# ─── Helpers ──────────────────────────────────────────────────────────────────

def _split_sms(text: str, max_chars: int = 1550) -> list[str]:
    """Split long messages into Twilio-safe chunks."""
    if len(text) <= max_chars:
        return [text]
    chunks = []
    while text:
        chunks.append(text[:max_chars])
        text = text[max_chars:]
    return chunks
