---
phase: 05
slug: kubernetes-connector
status: draft
nyquist_compliant: true
wave_0_complete: true
created: 2026-03-30
---

# Phase 05 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 8.x with pytest-asyncio |
| **Config file** | backend/pyproject.toml |
| **Quick run command** | `cd backend && uv run python -m pytest tests/test_integrations/ -q --tb=short` |
| **Full suite command** | `cd backend && uv run python -m pytest tests/ -q --tb=short` |
| **Estimated runtime** | ~35 seconds |

---

## Sampling Rate

- **After every task commit:** Run `cd backend && uv run python -m pytest tests/test_integrations/ -q --tb=short`
- **After every plan wave:** Run `cd backend && uv run python -m pytest tests/ -q --tb=short`
- **Before `/gsd:verify-work`:** Full suite must be green
- **Max feedback latency:** 35 seconds

---

## Test Strategy

Tests are co-created alongside implementation within each task (not pre-stubbed in a Wave 0). Each task that produces code also produces its corresponding test file in the same commit.

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | Status |
|---------|------|------|-------------|-----------|-------------------|--------|
| 05-01-01 | 01 | 1 | INTG-04 | unit | `pytest tests/test_integrations/test_k8s_blueprints.py tests/test_integrations/test_k8s_mappings.py` | pending |
| 05-01-02 | 01 | 1 | INTG-04 | unit | `pytest tests/test_integrations/test_k8s_connector.py` | pending |
| 05-01-03 | 01 | 1 | INTG-04 | integration | `pytest tests/test_integrations/test_k8s_sync.py` | pending |

*Status: pending / green / red / flaky*

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Real K8s cluster sync | INTG-04 | Requires live K8s cluster with service account token | Configure integration with real cluster URL + bearer token, trigger sync, verify entities and relations |

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify commands
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Tests co-created with implementation (no separate Wave 0 needed)
- [x] No watch-mode flags
- [x] Feedback latency < 35s
- [x] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
