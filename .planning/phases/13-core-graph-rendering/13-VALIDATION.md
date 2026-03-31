---
phase: 13
slug: core-graph-rendering
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-03-31
---

# Phase 13 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | None — no test framework in frontend |
| **Config file** | none — Wave 0 not applicable (no test setup this phase) |
| **Quick run command** | `cd frontend && npm run build` |
| **Full suite command** | `cd frontend && npm run build` |
| **Estimated runtime** | ~15 seconds |

---

## Sampling Rate

- **After every task commit:** Run `cd frontend && npm run build`
- **After every plan wave:** Run `cd frontend && npm run build` + visual inspection
- **Before `/gsd:verify-work`:** Build must pass + visual verification both themes
- **Max feedback latency:** 15 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|-----------|-------------------|-------------|--------|
| 13-01-01 | 01 | 1 | GRAPH-03 | build | `cd frontend && npm run build` | N/A | ⬜ pending |
| 13-01-02 | 01 | 1 | GRAPH-05 | build | `cd frontend && npm run build` | N/A | ⬜ pending |
| 13-01-03 | 01 | 1 | GRAPH-02 | manual-only | Visual verification | N/A | ⬜ pending |
| 13-01-04 | 01 | 1 | GRAPH-04 | manual-only | Visual verification | N/A | ⬜ pending |
| 13-01-05 | 01 | 1 | GRAPH-06 | manual-only | Toggle theme in browser | N/A | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

Existing infrastructure covers build verification. No test framework setup this phase.

- [x] `npm run build` available as type checking + compilation gate

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Custom node renders icon, title, badge | GRAPH-02 | Visual rendering — no snapshot tests | Open /data-model, verify node shows icon, title, entity count badge |
| Edge labels with cardinality | GRAPH-04 | Visual rendering | Verify edges show "relation_name → 1" or "→ *" labels |
| Dark/light theme rendering | GRAPH-06 | Theme toggle visual | Toggle theme, verify graph renders correctly in both |

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or Wave 0 dependencies
- [x] Sampling continuity: `npm run build` runs after every task
- [x] Wave 0 covers all MISSING references
- [x] No watch-mode flags
- [x] Feedback latency < 15s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
