# Requirements: Context Lake — v1.1 Update Graph System

**Defined:** 2026-03-31
**Core Value:** A unified, automatically-synced catalog of all software entities and their relationships, queryable as a knowledge graph for impact analysis and dependency understanding.

## v1.1 Requirements

Requirements for the graph system update. Each maps to roadmap phases.

### Graph Visualization

- [ ] **GVIZ-01**: User can explore the full catalog graph on a standalone page with multi-hop traversal controls (depth slider, type filters, layout controls)
- [ ] **GVIZ-02**: Graph nodes are color-coded by blueprint type with readable labels and proper sizing
- [ ] **GVIZ-03**: User can zoom, pan, and use a minimap to navigate large graphs
- [ ] **GVIZ-04**: Graph displays a legend mapping colors to entity types and edge styles to relation types

### Real-time Sync

- [ ] **SYNC-01**: Webhook endpoints receive push events from GitLab/GitHub/K8s and trigger incremental sync
- [ ] **SYNC-02**: Incoming webhooks are verified via HMAC signature to prevent spoofing

### Entity Provenance

- [x] **PROV-01**: System tracks which integration sourced each entity property with timestamp and connector ID
- [x] **PROV-02**: System resolves conflicts when multiple connectors write the same property using priority rules (manual > connector, newer > older) with audit trail
- [ ] **PROV-03**: Entity detail UI shows provenance badges on properties indicating their source

### Derived Properties

- [ ] **DERV-01**: User can define mirror properties that pull values from related entities via blueprint relation
- [ ] **DERV-02**: User can define calculation properties that aggregate across relations (count, avg, sum, min, max)
- [ ] **DERV-03**: Derived properties auto-update when source entities change (not just on read)

### Schema Validation

- [ ] **SCHM-01**: System validates blueprint changes against existing entities before applying (dry-run mode)
- [ ] **SCHM-02**: User can preview the impact of schema changes showing affected entity count and data changes needed
- [ ] **SCHM-03**: Validator cache is invalidated and rebuilt when blueprint schema changes

## v2 Requirements

Deferred to future release.

- **INTG-09**: Webhook real-time sync SSE status endpoint (deferred from v1.1 — SYNC covers webhook ingestion only)
- **GRPH-07**: Temporal graph queries (historical graph state for post-incident analysis)

## Out of Scope

| Feature | Reason |
|---------|--------|
| Login page / auth UI | Dev token sufficient for v1.1, revisit for v2 |
| MCP interface for AI agents | Build graph foundation first |
| Scorecard & Policy Engine | Get catalog data right before measuring compliance |
| Self-service Actions | Read-path first |
| Full RBAC | Basic JWT sufficient for single-org |
| SSO/SAML | Enterprise feature |
| Cloud provider connectors | Massive scope per provider |

## Traceability

Which phases cover which requirements. Updated during roadmap creation.

| Requirement | Phase | Status |
|-------------|-------|--------|
| GVIZ-01 | Phase 13 | Pending |
| GVIZ-02 | Phase 13 | Pending |
| GVIZ-03 | Phase 13 | Pending |
| GVIZ-04 | Phase 13 | Pending |
| SYNC-01 | Phase 12 | Pending |
| SYNC-02 | Phase 12 | Pending |
| PROV-01 | Phase 9 | Complete |
| PROV-02 | Phase 9 | Complete |
| PROV-03 | Phase 9 | Pending |
| DERV-01 | Phase 11 | Pending |
| DERV-02 | Phase 11 | Pending |
| DERV-03 | Phase 11 | Pending |
| SCHM-01 | Phase 10 | Pending |
| SCHM-02 | Phase 10 | Pending |
| SCHM-03 | Phase 10 | Pending |

**Coverage:**
- v1.1 requirements: 15 total
- Mapped to phases: 15
- Unmapped: 0

---
*Requirements defined: 2026-03-31*
*Last updated: 2026-03-31 — traceability updated with phase mappings*
