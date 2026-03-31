---
phase: 08
slug: web-ui
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-03-31
---

# Phase 08 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | Vitest + React Testing Library (frontend) |
| **Config file** | frontend/vitest.config.ts |
| **Quick run command** | `cd frontend && npx next build` |
| **Full suite command** | `cd frontend && npm run build && npm run lint` |
| **Estimated runtime** | ~30 seconds |

---

## Sampling Rate

- **After every task commit:** Run `cd frontend && npx next build`
- **After every plan wave:** Run `cd frontend && npm run build && npm run lint`
- **Before `/gsd:verify-work`:** Full build must succeed
- **Max feedback latency:** 30 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|-----------|-------------------|-------------|--------|
| 08-01-01 | 01 | 1 | - | build | `npx next build` | ❌ W0 | ⬜ pending |
| 08-01-02 | 01 | 1 | APUI-03 | build | `npx next build` | ❌ W0 | ⬜ pending |
| 08-02-01 | 02 | 2 | APUI-04 | build | `npx next build` | ❌ W0 | ⬜ pending |
| 08-02-02 | 02 | 2 | APUI-05 | build | `npx next build` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `frontend/` — Next.js project scaffolded via create-next-app
- [ ] shadcn/ui initialized with components.json
- [ ] Tailwind CSS configured

*Wave 0 is handled inline by the first plan task.*

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Visual layout matches UI-SPEC | All | Requires visual inspection | Compare rendered pages against UI-SPEC.md spacing, typography, color tokens |
| Graph visualization interaction | APUI-04 | Canvas rendering | Click nodes in graph tab, verify navigation works |
| Dark/light toggle | - | Visual | Toggle theme, verify all pages render correctly in both modes |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 30s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
