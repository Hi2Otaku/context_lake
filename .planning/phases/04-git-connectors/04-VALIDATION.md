---
phase: 04
slug: git-connectors
status: draft
nyquist_compliant: true
wave_0_complete: true
created: 2026-03-30
---

# Phase 04 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 8.x with pytest-asyncio |
| **Config file** | backend/pyproject.toml |
| **Quick run command** | `cd backend && uv run python -m pytest tests/test_integrations/ -q --tb=short` |
| **Full suite command** | `cd backend && uv run python -m pytest tests/ -q --tb=short` |
| **Estimated runtime** | ~25 seconds |

---

## Sampling Rate

- **After every task commit:** Run `cd backend && uv run python -m pytest tests/test_integrations/ -q --tb=short`
- **After every plan wave:** Run `cd backend && uv run python -m pytest tests/ -q --tb=short`
- **Before `/gsd:verify-work`:** Full suite must be green
- **Max feedback latency:** 30 seconds

---

## Test Strategy

Tests are co-created alongside implementation within each task (not pre-stubbed in a Wave 0). Each task that produces code also produces its corresponding test file in the same commit.

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | Status |
|---------|------|------|-------------|-----------|-------------------|--------|
| 04-01-01 | 01 | 1 | INTG-02/03 | unit | `pytest tests/test_integrations/test_pagination.py tests/test_integrations/test_multi_blueprint_sync.py` | pending |
| 04-01-02 | 01 | 1 | INTG-02/03 | unit | `pytest tests/test_integrations/test_blueprint_seed.py` | pending |
| 04-01-03 | 01 | 1 | INTG-02/03 | unit | `pytest tests/test_integrations/test_seed_wiring.py` | pending |
| 04-02-01 | 02 | 2 | INTG-02 | unit | `pytest tests/test_integrations/test_gitlab_connector.py tests/test_integrations/test_gitlab_mappings.py` | pending |
| 04-03-01 | 03 | 2 | INTG-03 | unit | `pytest tests/test_integrations/test_github_connector.py tests/test_integrations/test_github_mappings.py` | pending |

*Status: pending / green / red / flaky*

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Real GitLab API sync | INTG-02 | Requires live GitLab instance with PAT | Configure integration with real GitLab group, trigger sync, verify entities |
| Real GitHub API sync | INTG-03 | Requires live GitHub org with PAT | Configure integration with real GitHub org, trigger sync, verify entities |

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify commands
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Tests co-created with implementation (no separate Wave 0 needed)
- [x] No watch-mode flags
- [x] Feedback latency < 30s
- [x] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
