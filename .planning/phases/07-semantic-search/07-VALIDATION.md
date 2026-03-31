---
phase: 07
slug: semantic-search
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-03-31
---

# Phase 07 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 8.x + pytest-asyncio |
| **Config file** | backend/pyproject.toml |
| **Quick run command** | `cd backend && python -m pytest tests/ -q --tb=short` |
| **Full suite command** | `cd backend && python -m pytest tests/ -v --tb=long` |
| **Estimated runtime** | ~40 seconds |

---

## Sampling Rate

- **After every task commit:** Run `cd backend && python -m pytest tests/ -q --tb=short`
- **After every plan wave:** Run `cd backend && python -m pytest tests/ -v --tb=long`
- **Before `/gsd:verify-work`:** Full suite must be green
- **Max feedback latency:** 40 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|-----------|-------------------|-------------|--------|
| 07-01-01 | 01 | 1 | GRPH-05 | unit | `pytest tests/test_search/` | ❌ W0 | ⬜ pending |
| 07-01-02 | 01 | 1 | GRPH-06 | unit | `pytest tests/test_search/` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `backend/tests/test_search/test_semantic.py` — semantic search test stubs
- [ ] Mock EmbeddingService fixture for SQLite-based tests
- [ ] Vector type compiler override in conftest.py

*Existing pytest infrastructure covers framework needs.*

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Conceptual match quality | GRPH-06 | Requires human judgment on relevance | Search "payment processing" and verify results include related services even without literal match |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 40s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
