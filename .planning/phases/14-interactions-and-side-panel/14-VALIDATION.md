---
phase: 14
slug: interactions-and-side-panel
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-03-31
---

# Phase 14 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | None — no test framework in frontend |
| **Config file** | none |
| **Quick run command** | `cd frontend && npm run build` |
| **Full suite command** | `cd frontend && npm run build` |
| **Estimated runtime** | ~15 seconds |

---

## Sampling Rate

- **After every task commit:** Run `cd frontend && npm run build`
- **After every plan wave:** Run `cd frontend && npm run build` + visual inspection
- **Before `/gsd:verify-work`:** Build must pass + visual verification
- **Max feedback latency:** 15 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|-----------|-------------------|-------------|--------|
| 14-01-01 | 01 | 1 | INT-01 | build | `cd frontend && npm run build` | N/A | ⬜ pending |
| 14-01-02 | 01 | 1 | INT-02 | build+manual | `cd frontend && npm run build` | N/A | ⬜ pending |
| 14-01-03 | 01 | 1 | INT-03 | manual-only | Visual verification | N/A | ⬜ pending |
| 14-01-04 | 01 | 1 | INT-04 | build | `cd frontend && npm run build` | N/A | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

Existing infrastructure covers build verification. No test framework setup this phase.

- [x] `npm run build` available as type checking + compilation gate

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Node click highlights with accent border | INT-01 | Visual rendering | Click a node, verify 2px accent border + glow |
| Side panel shows blueprint details | INT-02 | Visual rendering + data | Click node, verify panel shows title, icon, description, properties, relations |
| Zoom/pan/fit-view controls work | INT-03 | Browser interaction | Test +/- zoom, drag pan, fit-view button |
| Catalog link navigates correctly | INT-04 | Navigation | Click "View entities" in panel, verify catalog page with correct filter |

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or Wave 0 dependencies
- [x] Sampling continuity: `npm run build` runs after every task
- [x] Wave 0 covers all MISSING references
- [x] No watch-mode flags
- [x] Feedback latency < 15s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
