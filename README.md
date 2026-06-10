# 🇮🇳 Welfare Scheme SMS Chatbot
**NSS Open Projects 2026 — Challenge 1.1**
*AI-Based Multilingual Chatbot for Welfare Scheme Awareness*

---

## What It Does

An SMS-based conversational assistant that helps rural Indians discover which government welfare schemes (PM-KISAN, Ayushman Bharat, NREGA, etc.) they qualify for — in **Hindi, Tamil, or English** — using any phone, including basic ₹500 keypad phones.

**Flow (5 SMS turns):**
```
User: START
Bot:  Welcome → choose language (1/2/3)
Bot:  What is your occupation? (1–5)
Bot:  Monthly income range? (1–4)
Bot:  Do you have a BPL card? (1/2/3)
Bot:  Gender? (1/2/3)
Bot:  Rural or urban? (1/2)
Bot:  ✅ Here are 3–5 schemes you qualify for...
      Reply 1–5 for document checklist of any scheme.
```

---

## Project Structure

```
welfare-chatbot/
├── app/
│   ├── main.py           # FastAPI app + Twilio webhook
│   ├── dialogue.py       # State machine (5-turn eligibility flow)
│   ├── conversation.py   # States, prompts, language constants
│   ├── matcher.py        # Eligibility matching engine
│   └── session_store.py  # In-memory sessions (Redis-ready)
├── data/
│   └── schemes.json      # 10 high-impact welfare schemes (EN/HI/TA)
├── tests/
│   └── test_chatbot.py   # 11 unit + integration tests
├── requirements.txt
├── render.yaml           # One-click Render deployment
└── .env.example
```

---

## Local Setup

### 1. Clone and install

```bash
git clone <your-repo>
cd welfare-chatbot
pip install -r requirements.txt
cp .env.example .env
```

### 2. Run the server

```bash
uvicorn app.main:app --reload --port 8000
```

### 3. Test without a phone (browser/curl)

```bash
# Start conversation
curl "http://localhost:8000/test/sms?phone=%2B91TEST&message=START"

# Choose Hindi
curl "http://localhost:8000/test/sms?phone=%2B91TEST&message=2"

# Choose Farmer
curl "http://localhost:8000/test/sms?phone=%2B91TEST&message=1"

# Income < ₹5000
curl "http://localhost:8000/test/sms?phone=%2B91TEST&message=1"

# Has BPL card
curl "http://localhost:8000/test/sms?phone=%2B91TEST&message=1"

# Male
curl "http://localhost:8000/test/sms?phone=%2B91TEST&message=1"

# Rural → triggers scheme results
curl "http://localhost:8000/test/sms?phone=%2B91TEST&message=1"
```

### 4. Run tests

```bash
pytest tests/ -v
```

---

## Twilio Setup (Real SMS)

### Step 1: Get a Twilio number
1. Sign up at [twilio.com](https://twilio.com) → free trial gives you ~$15 credit
2. Get an SMS-capable phone number
3. Copy your **Account SID** and **Auth Token** from the dashboard

### Step 2: Add to .env

```
TWILIO_ACCOUNT_SID=ACxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
TWILIO_AUTH_TOKEN=your_token
TWILIO_PHONE_NUMBER=+1xxxxxxxxxx
```

### Step 3: Deploy to Render (free tier)
1. Push this repo to GitHub
2. Go to [render.com](https://render.com) → New Web Service → connect your repo
3. Render auto-detects `render.yaml` — just add the 3 env vars
4. Copy your Render URL (e.g. `https://welfare-chatbot.onrender.com`)

### Step 4: Connect Twilio webhook
1. Twilio Console → Phone Numbers → your number → Messaging
2. Set **"A Message Comes In"** webhook to:
   ```
   https://welfare-chatbot.onrender.com/webhook/sms
   ```
3. Method: **HTTP POST**
4. Save → SMS to your Twilio number!

---

## Schemes Covered (10 high-impact)

| # | Scheme | Benefit |
|---|--------|---------|
| 1 | PM-KISAN | ₹6,000/year to farmers |
| 2 | Ayushman Bharat (PM-JAY) | ₹5 lakh/year health cover |
| 3 | PMAY-Gramin | ₹1.2L for rural housing |
| 4 | MGNREGA | 100 days paid work/year |
| 5 | Sukanya Samriddhi | 8.2% savings for girl child |
| 6 | PM Ujjwala | Free LPG for BPL women |
| 7 | PM SVAMITVA | Property rights card |
| 8 | PM Jan Dhan | Free bank account + insurance |
| 9 | e-Shram Card | ₹2L insurance for informal workers |
| 10 | PM MUDRA | ₹50K–₹10L business loan |

---

## Extending the Project

### Add more languages (e.g. Bengali)
1. Add `Language.BENGALI = "bn"` in `conversation.py`
2. Add Bengali strings to `PROMPTS` dict
3. Add `"name_bn"`, `"description_bn"`, `"documents_bn"` to each scheme in `schemes.json`

### Add more schemes
Just add entries to `data/schemes.json` following the existing format.

### Switch to Redis sessions (production)
Uncomment the Redis block in `session_store.py` and set `REDIS_URL` in env.

### Add AI/LLM fallback
For free-text queries (not just numbered menu), add a `/llm` module using:
- **LangChain + Gemini API** for intent parsing
- **RAG over schemes.json** to prevent hallucinated eligibility

```python
# Minimal LangChain RAG sketch
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.chains import RetrievalQA

llm = ChatGoogleGenerativeAI(model="gemini-1.5-flash")
# load schemes as documents, build vectorstore, chain → done
```

---

## Success Metrics (per problem statement)

| Metric | Target | How to test |
|--------|--------|-------------|
| Flow completion rate | ≥ 80% | Count sessions reaching SHOW_RESULTS |
| Comprehension score | ≥ 70% | Post-pilot quiz with 10–15 village users |
| Response time on 2G | < 3 seconds | Throttle test via network proxy |

---

## Keywords for Pilot Testing
Send these to test edge cases:
- `START` / `RESET` / `HI` → always resets session
- `DONE` → exits conversation after results
- Any invalid input → re-prompts the same question

---

*Built for NSS Open Projects 2026, IIT Roorkee.*
