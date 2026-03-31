---
phase: 06
slug: knowledge-graph
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-03-31
---

# Phase 06 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 8.x + pytest-asyncio |
| **Config file** | backend/pyproject.toml |
| **Quick run command** | `cd backend && python -m pytest tests/ -q --tb=short` |
| **Full suite command** | `cd backend && python -m pytest tests/ -v --tb=long` |
| **Estimated runtime** | ~35 seconds |

---

## Sampling Rate

- **After every task commit:** Run `cd backend && python -m pytest tests/ -q --tb=short`
- **After every plan wave:** Run `cd backend && python -m pytest tests/ -v --tb=long`
- **Before `/gsd:verify-work`:** Full suite must be green
- **Max feedback latency:** 35 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|-----------|-------------------|-------------|--------|
| 06-01-01 | 01 | 1 | GRPH-01 | unit | `pytest tests/test_graph/` | ❌ W0 | ⬜ pending |
| 06-01-02 | 01 | 1 | GRPH-04 | unit | `pytest tests/test_graph/` | ❌ W0 | ⬜ pending |
| 06-02-01 | 02 | 2 | GRPH-02 | unit | `pytest tests/test_graph/` | ❌ W0 | ⬜ pending |
| 06-02-02 | 02 | 2 | GRPH-03 | unit | `pytest tests/test_graph/` | ❌ W0 | ⬜ pending |
| 06-02-03 | 02 | 2 | GRPH-04 | unit | `pytest tests/test_graph/` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `backend/tests/test_graph/__init__.py` — test package
- [ ] `backend/tests/test_graph/conftest.py` — mock Neo4j driver fixtures
- [ ] Neo4j Python driver already in pyproject.toml dependencies

*Existing pytest infrastructure covers framework needs.*

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Neo4j graceful degradation | GRPH-04 | Requires stopping Neo4j container | Start app without Neo4j, verify entity CRUD works, graph endpoints return 503 |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 35s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
