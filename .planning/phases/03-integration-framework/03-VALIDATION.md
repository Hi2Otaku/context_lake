---
phase: 03
slug: integration-framework
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-03-30
---

# Phase 03 -- Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 8.x with pytest-asyncio 0.24.x |
| **Config file** | `backend/pyproject.toml` (pytest section) |
| **Quick run command** | `cd backend && uv run pytest tests/ -x -q --timeout=30` |
| **Full suite command** | `cd backend && uv run pytest tests/ -v --timeout=60` |
| **Lint command** | `cd backend && uv run ruff check src/ tests/` |
| **Estimated runtime** | ~15 seconds |

---

## Sampling Rate

- **After every task commit:** Run `cd backend && uv run pytest tests/ -x -q --timeout=30`
- **After every plan wave:** Run `cd backend && uv run pytest tests/ -v --timeout=60`
- **Before `/gsd:verify-work`:** Full suite must be green
- **Max feedback latency:** 15 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|-----------|-------------------|-------------|--------|
| 03-01-01 | 01 | 1 | INTG-01 | unit | `uv run pytest tests/test_integrations/test_models.py -v` | W0 | pending |
| 03-01-02 | 01 | 1 | INTG-01 | unit | `uv run pytest tests/test_integrations/test_encryption.py -v` | W0 | pending |
| 03-02-01 | 02 | 2 | INTG-05 | unit | `uv run pytest tests/test_integrations/test_mapping_engine.py -v` | W0 | pending |
| 03-02-02 | 02 | 2 | INTG-01 | unit | `uv run pytest tests/test_integrations/test_connector_base.py -v` | W0 | pending |
| 03-03-01 | 03 | 3 | INTG-06, INTG-07 | integration | `uv run pytest tests/test_integrations/test_sync.py -v` | W0 | pending |
| 03-03-02 | 03 | 3 | INTG-06, INTG-07 | integration | `uv run pytest tests/test_integrations/test_router.py -v` | W0 | pending |

*Status: pending / green / red / flaky*

---

## Wave 0 Requirements

- [ ] `tests/test_integrations/test_models.py` -- stubs for integration config and sync run models
- [ ] `tests/test_integrations/test_encryption.py` -- stubs for Fernet encryption round-trip
- [ ] `tests/test_integrations/test_mapping_engine.py` -- stubs for JQ expression evaluation and validation
- [ ] `tests/test_integrations/test_connector_base.py` -- stubs for connector lifecycle and mock connector
- [ ] `tests/test_integrations/test_sync.py` -- stubs for full/incremental sync flows
- [ ] `tests/test_integrations/test_router.py` -- stubs for REST API endpoint tests

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Docker Compose Redis + Celery worker startup | INTG-01 | Requires Docker runtime | Run `docker compose up -d redis celery-worker` and verify containers are healthy |
| Celery worker processes sync task | INTG-06 | Requires running Celery worker | Trigger sync via API, check worker logs for task execution |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 15s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
