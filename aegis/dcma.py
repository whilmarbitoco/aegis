"""DCMA memory-core client.

Two implementations behind one interface:
  - HttpDcma   : talks to the live DCMA server (http://localhost:3030)
  - StubDcma   : canned in-memory core for offline tests / CI

Endpoints mirror dcma_memory.py exactly.
"""
from __future__ import annotations

import abc
from typing import Any

import httpx


class DcmaClient(abc.ABC):
    @abc.abstractmethod
    def health(self) -> dict: ...

    @abc.abstractmethod
    def state(self) -> dict: ...

    @abc.abstractmethod
    def retrieve(self, query: str, limit: int = 20, depth: int = 3, decay: float = 0.7) -> dict: ...

    @abc.abstractmethod
    def graph(self, query: str, limit: int = 10, depth: int = 3, decay: float = 0.7) -> dict: ...

    @abc.abstractmethod
    def search(self, query: str, limit: int = 20) -> dict: ...

    @abc.abstractmethod
    def remember(self, name: str, type: str = "Concept", content: str | None = None,
                 tags: str | None = None, attributes: dict | None = None) -> dict: ...

    @abc.abstractmethod
    def ingest(self, text: str) -> dict: ...

    @abc.abstractmethod
    def relations(self, atom_id: str) -> dict: ...

    @abc.abstractmethod
    def tick(self) -> dict: ...

    @abc.abstractmethod
    def list_atoms(self, limit: int = 200, offset: int = 0) -> dict: ...

    @property
    def live(self) -> bool:
        return True


class HttpDcma(DcmaClient):
    def __init__(self, base_url: str, timeout: float = 30.0):
        self.base = base_url.rstrip("/")
        self._client = httpx.Client(timeout=timeout)

    def _get(self, path: str, params: dict | None = None) -> dict:
        r = self._client.get(f"{self.base}{path}", params=params)
        r.raise_for_status()
        return r.json()

    def _post(self, path: str, json: dict | None = None) -> dict:
        r = self._client.post(f"{self.base}{path}", json=json or {})
        r.raise_for_status()
        return r.json()

    def health(self) -> dict:
        return self._get("/health")

    def state(self) -> dict:
        return self._get("/state")

    def retrieve(self, query: str, limit: int = 20, depth: int = 3, decay: float = 0.7) -> dict:
        return self._get("/retrieve", {"q": query, "limit": limit, "depth": depth, "decay": decay})

    def graph(self, query: str, limit: int = 10, depth: int = 3, decay: float = 0.7) -> dict:
        return self._get("/graph", {"q": query, "limit": limit, "depth": depth, "decay": decay})

    def search(self, query: str, limit: int = 20) -> dict:
        return self._get("/search", {"q": query, "limit": limit})

    def remember(self, name: str, type: str = "Concept", content: str | None = None,
                 tags: str | None = None, attributes: dict | None = None) -> dict:
        data: dict[str, Any] = {"name": name, "type": type}
        if content:
            data["content"] = content
        if tags:
            data["tags"] = tags
        if attributes:
            data["attributes"] = attributes
        return self._post("/remember", data)

    def ingest(self, text: str) -> dict:
        return self._post("/ingest", {"text": text})

    def relations(self, atom_id: str) -> dict:
        return self._get(f"/atoms/{atom_id}/relations")

    def tick(self) -> dict:
        return self._post("/tick")

    def list_atoms(self, limit: int = 200, offset: int = 0) -> dict:
        return self._get("/atoms", {"limit": limit, "offset": offset})


class StubDcma(DcmaClient):
    """Canned memory core for offline tests. Deterministic, no network."""

    def __init__(self):
        self._atoms = [
            {"id": "a1", "name": "docstream", "atom_type": "Project",
             "content": "OCR+AI document-to-CSV pipeline", "salience": 0.8},
            {"id": "a2", "name": "KLIMA", "atom_type": "Project",
             "content": "IoT/ML climate monitoring startup", "salience": 0.9},
            {"id": "a3", "name": "biyahe", "atom_type": "Project",
             "content": "ride-hailing car rental backend", "salience": 0.7},
        ]
        self._relations = [
            {"src_name": "docstream", "rel_type": "ImplementedBy", "dst_name": "Ciel"},
        ]

    @property
    def live(self) -> bool:
        return False

    def health(self) -> dict:
        return {"status": "ok", "atoms": len(self._atoms), "relations": len(self._relations), "tick": 1}

    def state(self) -> dict:
        return self.health()

    def _match(self, query: str, limit: int) -> list[dict]:
        q = query.lower()
        hits = [a for a in self._atoms if q in a["name"].lower() or q in (a.get("content") or "").lower()]
        return hits[:limit]

    def retrieve(self, query: str, limit: int = 20, depth: int = 3, decay: float = 0.7) -> dict:
        return {"query": query, "method": "activation", "total": len(self._match(query, limit)),
                "atoms": self._match(query, limit), "relations": self._relations}

    def graph(self, query: str, limit: int = 10, depth: int = 3, decay: float = 0.7) -> dict:
        return {"query": query, "query_atoms": self._match(query, limit),
                "related": self._match(query, limit), "relations": self._relations}

    def search(self, query: str, limit: int = 20) -> dict:
        return {"query": query, "total": len(self._match(query, limit)), "atoms": self._match(query, limit)}

    def remember(self, name: str, type: str = "Concept", content: str | None = None,
                 tags: str | None = None, attributes: dict | None = None) -> dict:
        atom = {"id": f"stub{len(self._atoms)+1}", "name": name, "atom_type": type,
                "content": content, "salience": 0.5}
        self._atoms.append(atom)
        return atom

    def ingest(self, text: str) -> dict:
        return {"atoms_created": 0, "relations_found": 0, "entity_names": []}

    def relations(self, atom_id: str) -> dict:
        return {"outgoing": [], "incoming": []}

    def tick(self) -> dict:
        return {"tick": 2, "convergence": {"converged": True, "iterations": 1}}

    def list_atoms(self, limit: int = 200, offset: int = 0) -> dict:
        return {"atoms": self._atoms, "total": len(self._atoms)}


def get_dcma(config) -> DcmaClient:
    if config.use_stub_dcma:
        return StubDcma()
    return HttpDcma(config.dcma_url)
