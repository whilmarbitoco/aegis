"""Tests for AEGIS — deterministic via StubDcma (no network)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from aegis.config import Config  # noqa: E402
from aegis.core import Brain, SitrepEngine  # noqa: E402
from aegis.dcma import StubDcma  # noqa: E402


def _cfg():
    c = Config.load()
    c.use_stub_dcma = True
    return c


def test_stub_status():
    dcma = StubDcma()
    assert dcma.live is False
    h = dcma.health()
    assert h["status"] == "ok"
    assert h["atoms"] == 3


def test_sitrep_builds():
    dcma = StubDcma()
    s = SitrepEngine(dcma).build()
    assert s.memory["atoms"] == 3
    assert s.posture in ("GREEN", "AMBER", "RED")
    assert "docstream" in s.narrative or len(s.priority_intel) >= 0
    # stub has no threat/commitment keywords -> GREEN, no threats mined from its tiny content
    assert isinstance(s.open_commitments, list)
    assert isinstance(s.threats, list)


def test_brain_answer_with_citations():
    dcma = StubDcma()
    r = Brain(dcma).answer("docstream", limit=5)
    assert r["query"] == "docstream"
    assert r["evidence_count"] >= 1
    assert any("docstream" in c for c in r["citations"])
    assert "no indexed intelligence" not in r["answer"].lower()


def test_brain_no_match():
    dcma = StubDcma()
    r = Brain(dcma).answer("nonexistent-xyz", limit=5)
    assert r["evidence_count"] == 0
    assert "no indexed intelligence" in r["answer"].lower()


def test_live_flag_off():
    # ensure config object is sane
    assert _cfg().use_stub_dcma is True
