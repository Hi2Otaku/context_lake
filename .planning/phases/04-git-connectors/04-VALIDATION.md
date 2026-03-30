---
phase: 04
slug: git-connectors
status: draft
nyquist_compliant: false
wave_0_complete: false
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

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|-----------|-------------------|-------------|--------|
| 04-01-01 | 01 | 1 | INTG-02/03 | unit | `pytest tests/test_integrations/test_gitlab_connector.py` | ❌ W0 | ⬜ pending |
| 04-01-02 | 01 | 1 | INTG-02/03 | unit | `pytest tests/test_integrations/test_github_connector.py` | ❌ W0 | ⬜ pending |
| 04-02-01 | 02 | 2 | INTG-02/03 | integration | `pytest tests/test_integrations/test_git_sync.py` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/test_integrations/test_gitlab_connector.py` — stubs for GitLab connector unit tests
- [ ] `tests/test_integrations/test_github_connector.py` — stubs for GitHub connector unit tests
- [ ] `tests/test_integrations/test_git_sync.py` — stubs for end-to-end sync integration tests

*Existing test infrastructure (conftest.py, async SQLite sessions, JWT fixtures) covers all shared needs.*

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Real GitLab API sync | INTG-02 | Requires live GitLab instance with PAT | Configure integration with real GitLab group, trigger sync, verify entities |
| Real GitHub API sync | INTG-03 | Requires live GitHub org with PAT | Configure integration with real GitHub org, trigger sync, verify entities |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 30s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
