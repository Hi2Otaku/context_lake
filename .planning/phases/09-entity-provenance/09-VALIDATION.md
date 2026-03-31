---
phase: 09
slug: entity-provenance
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-03-31
---

# Phase 09 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 8.x + pytest-asyncio (backend), Next.js build (frontend) |
| **Config file** | backend/pyproject.toml |
| **Quick run command** | `cd backend && python -m pytest tests/ -q --tb=short` |
| **Full suite command** | `cd backend && python -m pytest tests/ -v --tb=long` |
| **Estimated runtime** | ~45 seconds |

---

## Sampling Rate

- **After every task commit:** Run `cd backend && python -m pytest tests/ -q --tb=short`
- **After every plan wave:** Run full suite
- **Before `/gsd:verify-work`:** Full suite must be green
- **Max feedback latency:** 45 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|-----------|-------------------|-------------|--------|
| 09-01-01 | 01 | 1 | PROV-01 | unit | `pytest tests/test_provenance/` | ❌ W0 | ⬜ pending |
| 09-01-02 | 01 | 1 | PROV-02 | unit | `pytest tests/test_provenance/` | ❌ W0 | ⬜ pending |
| 09-02-01 | 02 | 2 | PROV-01 | integration | `pytest tests/test_provenance/` | ❌ W0 | ⬜ pending |
| 09-02-02 | 02 | 2 | PROV-02 | integration | `pytest tests/test_provenance/` | ❌ W0 | ⬜ pending |
| 09-03-01 | 03 | 3 | PROV-03 | build | `cd frontend && npx next build` | ✅ | ⬜ pending |
| 09-03-02 | 03 | 3 | PROV-03 | build | `cd frontend && npx next build` | ✅ | ⬜ pending |
| 09-03-03 | 03 | 3 | PROV-03 | visual | manual | - | ⬜ pending |

---

## Wave 0 Requirements

- [ ] `backend/tests/test_provenance/__init__.py` — test package
- [ ] `backend/tests/test_provenance/conftest.py` — mock provenance fixtures

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Provenance badges visible on properties | PROV-03 | Visual rendering | View entity detail, verify badge icons + tooltips |
| Conflict warning icons display correctly | PROV-03 | Visual rendering | Create conflicting writes, verify yellow warning icon |
| Expandable audit trail works | PROV-03 | Interaction | Click badge, verify history expands inline |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 45s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
