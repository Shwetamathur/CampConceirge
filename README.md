# Camp Concierge — Voice-Enabled Summer Camp Registration

A fully autonomous, multi-agent **voice** service that registers a parent's child
for [Running Brook Camps](https://www.runningbrook.org/how-to-register).

A parent speaks to the agent, which asks: **son or daughter → how old → eligible
camps → tuition + open sessions → "register now?"** On *yes*, it emails a
registration summary to `shweta.webapp@gmail.com`.

## Architecture

```
Parent (browser mic)
   │  speech
   ▼
ElevenLabs ConvAI        (speech-to-text, turn-taking, text-to-speech)
   │  OpenAI-compatible Chat Completions  (Custom LLM)
   ▼
FastAPI  POST /v1/chat/completions  (app/main.py)
   ▼
LangGraph supervisor  (app/graph.py)
   ├─ intake agent        gender + age              (app/agents/intake.py)
   ├─ advisor agent       camps + tuition  ← NEBIUS (app/agents/advisor.py)
   └─ registration agent  yes/no → email           (app/agents/registration.py)
                                  │
                                  ▼  Resend → shweta.webapp@gmail.com  (app/tools/email_tool.py)
```

- **ElevenLabs** is the ears/mouth; **LangGraph** is the brain.
- The **Camp Advisor** node is the required **Nebius Token Factory** model call.
- ConvAI re-sends the full transcript each turn, so the graph rebuilds state from
  history (`hydrate` in `app/graph.py`) — no external session store needed.
- Camp data is seeded in `app/data/camps.py` from the live registration page.

## Setup

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows  (source .venv/bin/activate on macOS/Linux)
pip install -r requirements.txt
cp .env.example .env            # then fill in keys
```

Fill `.env`:

| Var | What |
| --- | --- |
| `NEBIUS_API_KEY` | Nebius Token Factory key (https://studio.nebius.com) |
| `NEBIUS_MODEL` | e.g. `meta-llama/Llama-3.3-70B-Instruct` |
| `RESEND_API_KEY` | Resend key (https://resend.com) |
| `EMAIL_FROM` | Verified sender, e.g. `onboarding@resend.dev` for tests |
| `REGISTRATION_EMAIL_TO` | `shweta.webapp@gmail.com` |
| `ELEVENLABS_AGENT_ID` | Your ConvAI agent id (for the widget) |

## Run

```bash
uvicorn app.main:app --reload --port 8000
```

- Health check: `GET http://localhost:8000/health`
- Voice demo page: `http://localhost:8000/`

### Wire up ElevenLabs ConvAI (one-time)

1. Create a **Conversational AI** agent at https://elevenlabs.io.
2. Set **LLM → Custom LLM**, URL = `https://<public-host>/v1/chat/completions`.
   For local dev, expose the server with `ngrok http 8000` and use the ngrok URL.
3. Give it a short greeting and a system prompt enforcing the question order
   (son/daughter → age → camps → tuition + open sessions → "register now?").
   The LangGraph backend also enforces this, so the prompt is just a backstop.
4. Copy the agent id into `static/widget.html` (`agent-id="..."`) or `.env`.
5. Open `http://localhost:8000/`, tap the widget, and talk.

## Verify

```bash
# Unit / flow tests (offline — Nebius + Resend are stubbed)
pytest -q

# Endpoint smoke test (non-streaming)
curl -s http://localhost:8000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{"messages":[{"role":"user","content":"register my daughter, she is 10"}]}'
```

To verify a **real** email + the **real Nebius** call, set valid keys in `.env`,
then POST a transcript ending in "yes" (or speak the full flow in the widget) and
confirm the message arrives at `shweta.webapp@gmail.com`.

## Notes / follow-ups

- Add a Twilio phone number on top of the same Custom LLM endpoint to let parents
  dial in (no code change to the brain).
- `app/data/camps.py` is statically seeded for reliability; a scheduled re-scrape
  could refresh it.
