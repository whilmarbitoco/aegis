"""AEGIS FastAPI application: C2 console over the live memory graph."""
from __future__ import annotations

import os

import httpx
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel

from aegis.config import Config
from aegis.core import Brain, SitrepEngine
from aegis.dcma import get_dcma

config = Config.load()
dcma = get_dcma(config)
sitrep_engine = SitrepEngine(dcma)
brain = Brain(dcma)

app = FastAPI(title="AEGIS", version="0.1.0")


class QueryIn(BaseModel):
    query: str
    limit: int = 12
    depth: int = 3
    decay: float = 0.7


class SendIn(BaseModel):
    channel: str = "telegram"   # telegram | stdout
    mode: str = "sitrep"        # sitrep | status


def _console_html() -> str:
    override = config.console_html or os.path.join(os.path.dirname(__file__), "console.html")
    try:
        with open(override, "r", encoding="utf-8") as fh:
            return fh.read()
    except FileNotFoundError:
        return "<h1>AEGIS</h1><p>console.html missing.</p>"


@app.get("/", response_class=HTMLResponse)
def console():
    return HTMLResponse(_console_html())


@app.get("/api/status")
def status():
    try:
        h = dcma.health()
        return {
            "core": "ONLINE",
            "memory_core": h.get("status", "unknown").upper(),
            "atoms": h.get("atoms"), "relations": h.get("relations"), "tick": h.get("tick"),
            "live": dcma.live,
        }
    except Exception as e:  # pragma: no cover - network edge
        return JSONResponse(status_code=503, content={"core": "ONLINE", "memory_core": "UNREACHABLE", "error": str(e)})


@app.get("/api/sitrep")
def sitrep():
    try:
        s = sitrep_engine.build()
        return s.__dict__
    except Exception as e:  # pragma: no cover
        return JSONResponse(status_code=502, content={"error": str(e)})


@app.post("/api/query")
def query(payload: QueryIn):
    try:
        return brain.answer(payload.query, payload.limit, payload.depth, payload.decay)
    except Exception as e:  # pragma: no cover
        return JSONResponse(status_code=502, content={"error": str(e)})


@app.post("/api/send")
def send(payload: SendIn):
    from aegis.deliver import deliver
    text = sitrep_engine.build().narrative if payload.mode == "sitrep" else _status_line()
    return deliver(config, payload.channel, text)


def _status_line() -> str:
    h = dcma.health()
    return f"AEGIS ONLINE | atoms={h.get('atoms')} relations={h.get('relations')} tick={h.get('tick')}"


def main():
    import uvicorn
    uvicorn.run(app, host=config.host, port=config.port)


if __name__ == "__main__":
    main()
