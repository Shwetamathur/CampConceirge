"""FastAPI server exposing an OpenAI-compatible Custom LLM endpoint for ElevenLabs.

ElevenLabs Conversational AI (Custom LLM) calls POST /v1/chat/completions with the
full transcript and expects an OpenAI-format response (streaming SSE or a single
JSON body). We feed the transcript to the LangGraph brain and return its reply.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.graph import process_turn

app = FastAPI(title="Camp Concierge")


@app.on_event("startup")
def _nebius_warmup() -> None:
    """Fire one Nebius model call in the background at boot (keeps Nebius in the
    loop without adding latency to any conversation)."""
    import threading

    from app.agents import flow

    def _run() -> None:
        try:
            line = flow.nebius_warmup()
            print(f"[startup] Nebius OK: {line[:80]!r}", file=sys.stderr)
        except Exception as exc:  # pragma: no cover - best-effort warmup
            print(f"[startup] Nebius warmup failed: {exc}", file=sys.stderr)

    threading.Thread(target=_run, daemon=True).start()

_STATIC_DIR = Path(__file__).resolve().parent.parent / "static"
if _STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(_STATIC_DIR)), name="static")


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/")
def index() -> FileResponse:
    return FileResponse(str(_STATIC_DIR / "widget.html"))


@app.get("/site")
def fake_site() -> FileResponse:
    """Mock Running Brook landing page with the voice widget docked bottom-right."""
    return FileResponse(str(_STATIC_DIR / "runningbrook.html"))


def _completion_id() -> str:
    return f"chatcmpl-camp-{int(time.time() * 1000)}"


# OpenAI-style tool call that tells ElevenLabs ConvAI to hang up. Requires the
# "End call" system tool to be enabled on the agent.
_END_CALL = {
    "index": 0, "id": "call_end_call", "type": "function",
    "function": {"name": "end_call", "arguments": "{}"},
}


def _stream(reply: str, model: str, end_call: bool):
    """Yield the reply as OpenAI chat.completion.chunk SSE events."""
    cid = _completion_id()
    created = int(time.time())

    def chunk(delta: dict, finish=None) -> str:
        payload = {
            "id": cid,
            "object": "chat.completion.chunk",
            "created": created,
            "model": model,
            "choices": [{"index": 0, "delta": delta, "finish_reason": finish}],
        }
        return f"data: {json.dumps(payload)}\n\n"

    yield chunk({"role": "assistant"})
    yield chunk({"content": reply})
    if end_call:
        # Speak the goodbye, then ask ElevenLabs to end the call.
        yield chunk({"tool_calls": [_END_CALL]})
        yield chunk({}, finish="tool_calls")
    else:
        yield chunk({}, finish="stop")
    yield "data: [DONE]\n\n"


def _check_auth(request: Request) -> None:
    """Reject calls that don't carry the shared Bearer key (when one is set)."""
    expected = settings.custom_llm_api_key
    if not expected:
        return  # check disabled (dev)
    header = request.headers.get("authorization", "")
    token = header[7:] if header.lower().startswith("bearer ") else ""
    if token != expected:
        raise HTTPException(status_code=401, detail="Invalid or missing API key")


@app.post("/v1/chat/completions")
async def chat_completions(request: Request):
    _check_auth(request)
    body = await request.json()
    messages = body.get("messages", [])
    model = body.get("model", settings.nebius_model)
    stream = bool(body.get("stream", False))

    reply, end_call = process_turn(messages)

    if stream:
        return StreamingResponse(
            _stream(reply, model, end_call), media_type="text/event-stream"
        )

    message = {"role": "assistant", "content": reply}
    if end_call:
        message["tool_calls"] = [_END_CALL]
    return JSONResponse(
        {
            "id": _completion_id(),
            "object": "chat.completion",
            "created": int(time.time()),
            "model": model,
            "choices": [
                {
                    "index": 0,
                    "message": message,
                    "finish_reason": "tool_calls" if end_call else "stop",
                }
            ],
            "usage": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0},
        }
    )


@app.post("/{full_path:path}")
async def chat_completions_alias(full_path: str, request: Request):
    """Accept the OpenAI call on any path (e.g. if the client appends/trims
    /chat/completions to the configured base URL)."""
    return await chat_completions(request)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host=settings.host, port=settings.port, reload=True)
