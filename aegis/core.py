"""AEGIS intelligence core.

SitrepEngine  -- turns the live memory graph into a military-style SITREP.
Brain         -- answers free-text questions via graph traversal with citations.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from aegis.dcma import DcmaClient


THREAT_KEYWORDS = ["contradiction", "conflict", "risk", "blocker", "fail", "error", "stale", "overdue"]
COMMITMENT_KEYWORDS = ["commitment", "todo", "pending", "assigned", "owner", "deadline", "must", "should"]


@dataclass
class Sitrep:
    classification: str
    generated_at: str
    posture: str           # GREEN / AMBER / RED
    core_status: str
    memory: dict           # {atoms, relations, tick}
    priority_intel: list[dict]
    open_commitments: list[dict]
    threats: list[dict]
    narrative: str


class SitrepEngine:
    def __init__(self, dcma: DcmaClient):
        self.dcma = dcma

    def _all_atoms(self, cap: int = 2000) -> list[dict]:
        """Page through the real /atoms list (carries content + tags)."""
        atoms: list[dict] = []
        offset = 0
        while len(atoms) < cap:
            try:
                page = self.dcma.list_atoms(limit=200, offset=offset)
            except Exception:
                break
            batch = page.get("atoms", [])
            if not batch:
                break
            atoms.extend(batch)
            if len(batch) < 200:
                break
            offset += 200
        return atoms

    def build(self) -> Sitrep:
        import datetime as dt
        state = self.dcma.state()
        # Mine the real atom store (not an empty-query retrieve) for content.
        atoms = self._all_atoms()

        priority = self._top_atoms(atoms, top=8)
        commitments = self._scan(atoms, COMMITMENT_KEYWORDS)
        threats = self._scan(atoms, THREAT_KEYWORDS)

        posture = "GREEN"
        if threats:
            posture = "RED" if len(threats) >= 3 else "AMBER"

        narrative = self._narrative(state, priority, commitments, threats, posture)
        return Sitrep(
            classification="// AEGIS SITREP // HUMINT-OPS // EYES ONLY",
            generated_at=dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%SZ"),
            posture=posture,
            core_status=state.get("status", "unknown").upper(),
            memory={"atoms": state.get("atoms"), "relations": state.get("relations"), "tick": state.get("tick")},
            priority_intel=priority,
            open_commitments=commitments,
            threats=threats,
            narrative=narrative,
        )

    # --- internals ---
    def _top_atoms(self, atoms: list[dict], top: int) -> list[dict]:
        def sal(a):
            return float(a.get("salience") or a.get("rank") or 0)
        ranked = sorted(atoms, key=sal, reverse=True)
        return [{"name": a.get("name"), "type": a.get("atom_type"), "salience": sal(a),
                 "content": (a.get("content") or "")[:160]} for a in ranked[:top]]

    def _scan(self, atoms: list[dict], keywords: list[str]) -> list[dict]:
        hits = []
        for a in atoms:
            content = (a.get("content") or "")
            name = a.get("name", "")
            hay = f"{name} {content}".lower()
            if any(k in hay for k in keywords):
                # extract a concise snippet around the first keyword
                snippet = self._snippet(content or name, keywords)
                hits.append({"name": name, "type": a.get("atom_type"), "snippet": snippet})
        return hits[:12]

    def _snippet(self, text: str, keywords: list[str], span: int = 120) -> str:
        low = text.lower()
        for k in keywords:
            i = low.find(k)
            if i >= 0:
                s = max(0, i - span // 3)
                return text[s:s + span].strip().replace("\n", " ")
        return text[:span].strip()

    def _narrative(self, state, priority, commitments, threats, posture) -> str:
        lines = [
            f"Memory core reports {state.get('atoms')} active atoms across "
            f"{state.get('relations')} relations (tick {state.get('tick')}).",
            f"Operational posture: {posture}.",
        ]
        if priority:
            top = ", ".join(p["name"] for p in priority[:5])
            lines.append(f"Priority focus areas: {top}.")
        if commitments:
            lines.append(f"{len(commitments)} open commitment(s) tracked in memory.")
        if threats:
            lines.append(f"{len(threats)} item(s) flagged for review: "
                         + "; ".join(t["name"] for t in threats[:5]) + ".")
        else:
            lines.append("No active threats detected in memory graph.")
        return " ".join(lines)


class Brain:
    """Free-text 'query the brain' with citation-backed answers."""

    def __init__(self, dcma: DcmaClient):
        self.dcma = dcma

    def answer(self, query: str, limit: int = 12, depth: int = 3, decay: float = 0.7) -> dict:
        result = self.dcma.graph(query, limit=limit, depth=depth, decay=decay)
        atoms = result.get("atoms", []) or result.get("query_atoms", []) or []
        related = result.get("related", [])
        relations = result.get("relations", [])

        # Build a synthesis from retrieved content.
        ev = []
        for a in (atoms + related)[:limit]:
            name = a.get("name")
            content = (a.get("content") or "").strip()
            if name:
                ev.append({"name": name, "type": a.get("atom_type"), "content": content[:200]})

        answer = self._synthesize(query, ev, relations)
        citations = [f"{e['name']}" + (f": {e['content'][:90]}" if e["content"] else "") for e in ev[:8]]
        return {"query": query, "answer": answer, "citations": citations,
                "evidence_count": len(ev)}

    def _synthesize(self, query: str, evidence: list[dict], relations: list[dict]) -> str:
        if not evidence:
            return (f"No indexed intelligence matches '{query}'. "
                    f"The brain has no citation-backed basis to answer. Recommend ingest or refine query.")
        parts = [f"Based on {len(evidence)} indexed record(s):"]
        for e in evidence[:6]:
            snippet = e["content"] if e["content"] else f"{e['type']} record."
            parts.append(f"- {e['name']}: {snippet}")
        if relations:
            rel_lines = []
            for r in relations[:5]:
                rel_lines.append(f"{r.get('src_name')} --[{r.get('rel_type')}]--> {r.get('dst_name')}")
            parts.append("Known links: " + " | ".join(rel_lines))
        return "\n".join(parts)
