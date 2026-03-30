---
phase: 1
slug: data-model-foundation
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-03-30
---

# Phase 1 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 8.x |
| **Config file** | backend/pyproject.toml (pytest section) |
| **Quick run command** | `cd backend && uv run pytest tests/ -x -q` |
| **Full suite command** | `cd backend && uv run pytest tests/ -v --tb=short` |
| **Estimated runtime** | ~10 seconds |

---

## Sampling Rate

- **After every task commit:** Run `cd backend && uv run pytest tests/ -x -q`
- **After every plan wave:** Run `cd backend && uv run pytest tests/ -v --tb=short`
- **Before `/gsd:verify-work`:** Full suite must be green
- **Max feedback latency:** 10 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|-----------|-------------------|-------------|--------|
| 1-01-01 | 01 | 0 | DMOD-09 | setup | `uv run pytest --co -q` | ❌ W0 | ⬜ pending |
| 1-01-02 | 01 | 1 | DMOD-01 | unit | `uv run pytest tests/test_blueprints.py -v` | ❌ W0 | ⬜ pending |
| 1-01-03 | 01 | 1 | DMOD-02 | unit | `uv run pytest tests/test_property_types.py -v` | ❌ W0 | ⬜ pending |
| 1-02-01 | 02 | 1 | DMOD-03 | unit | `uv run pytest tests/test_relations.py -v` | ❌ W0 | ⬜ pending |
| 1-02-02 | 02 | 1 | DMOD-04 | unit | `uv run pytest tests/test_reverse_relations.py -v` | ❌ W0 | ⬜ pending |
| 1-02-03 | 02 | 1 | DMOD-05 | unit | `uv run pytest tests/test_cascade.py -v` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `backend/tests/conftest.py` — shared fixtures (db session, test client)
- [ ] `backend/tests/test_blueprints.py` — stubs for DMOD-01, DMOD-02
- [ ] `backend/tests/test_relations.py` — stubs for DMOD-03, DMOD-04
- [ ] `backend/tests/test_cascade.py` — stubs for DMOD-05
- [ ] pytest + pytest-asyncio install via uv

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Blueprint persists across server restart | DMOD-09 | Requires service restart | Create blueprint, restart FastAPI, verify blueprint still retrievable |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 10s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
