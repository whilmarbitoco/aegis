# AEGIS — Autonomous Intelligence Briefing System

> C2 command & control console over your **live memory graph**.

AEGIS turns a graph memory (DCMA) into an operational intelligence console: it mines your
real memory for open commitments and threats, synthesizes a military-style **SITREP** with an
auto-derived posture (GREEN / AMBER / RED), and lets you **query the brain** with answers that
are **citation-backed** by the graph — no hallucinated claims.

Built as a surprise overnight build. Not generic: it runs on *your* actual cognitive footprint
(952 atoms / 6341 relations at time of build), not mock data.

## Architecture

```
        ┌───────────────────────────────────────────┐
        │              AEGIS CONSOLE (C2)             │
        │   dark command UI — SITREP + query + push   │
        └───────────────┬─────────────────┬──────────┘
                        │                 │
                 /api/sitrep         /api/query
                        │                 │
        ┌───────────────▼────┐   ┌─────────▼────────┐
        │  SitrepEngine     │   │  Brain (Q&A)      │
        │  posture + mining │   │  graph traversal  │
        └───────────────┬────┘   └─────────┬────────┘
                        │                 │
                        ▼                 ▼
                 ┌──────────────────────────────┐
                 │   DCMA memory core (HTTP)    │
                 │   /atoms /retrieve /graph    │
                 │   /remember /ingest /tick    │
                 └──────────────────────────────┘
```

## Endpoints

| Method | Path | Purpose |
|--------|------|---------|
| GET  | `/`                | C2 console (dark UI) |
| GET  | `/api/status`     | core + memory-core health |
| GET  | `/api/sitrep`     | synthesized SITREP (posture, commitments, threats, narrative) |
| POST | `/api/query`      | `{query,limit,depth,decay}` → citation-backed answer |
| POST | `/api/send`       | push SITREP to Telegram / stdout |

## Run (against live DCMA)

```bash
uv pip install --python /opt/data/.venv/bin/python -e .
USE_STUB_DCMA=false AEGIS_PORT=8080 python -m aegis.app
# open http://localhost:8080
```

## Run (offline / CI — no DCMA needed)

```bash
USE_STUB_DCMA=true python -m aegis.app
python -m pytest tests/ -q   # 5 deterministic tests
```

## Optional upgrades (honor your "no generic" bar)

- `AEGIS_LLM_MODEL` + `AEGIS_LLM_API_KEY` — upgrade SITREP narrative + answers to prose via litellm.
- `TELEGRAM_BOT_TOKEN` — push the daily SITREP to your chat (cron-ready).
- A real **Joy** reasoning brain can replace the deterministic `Brain` by implementing the
  `DcmaClient`-style interface and pointing `JOY_URL` (adapter slot reserved in `dcma.py`).

## Notes

- Per plotting rule, any data charts render light/readable even inside the dark UI.
- SITREP posture is threshold-based: ≥3 flagged items → RED, 1–2 → AMBER, else GREEN.
  Tune `THREAT_KEYWORDS` / `COMMITMENT_KEYWORDS` in `aegis/core.py`.

## Status

P0 complete: console + SITREP + citation-backed query, verified live against the real graph.
Repo: https://github.com/whilmarbitoco/aegis
