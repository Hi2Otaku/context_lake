# Phase 5: Kubernetes Connector - Context

**Gathered:** 2026-03-30
**Status:** Ready for planning

<domain>
## Phase Boundary

Kubernetes connector that extends BaseConnector to sync cluster infrastructure state (namespaces, deployments, pods, services, StatefulSets, DaemonSets, Jobs, CronJobs, ReplicaSets, Nodes) into the catalog as live entities with K8s-native relations. Includes: connector implementation, K8s blueprint definitions, JQ mapping configs, bearer token auth, namespace filtering, stale entity cleanup, and connector-level tests. Does NOT include: Watch API real-time sync (deferred), Ingress/ConfigMap/Secret entities (deferred), or multi-cluster management.

</domain>

<decisions>
## Implementation Decisions

### Entity Types & Relations
- **D-01:** Full K8s resource hierarchy — Namespace, Deployment, Pod, Service, StatefulSet, DaemonSet, Job, CronJob, ReplicaSet, Node. Maximum coverage for infrastructure queries and blast radius analysis.
- **D-02:** Relations follow K8s ownerReferences — Pod owned by ReplicaSet, ReplicaSet owned by Deployment, Deployment in Namespace, etc. Automatic, matches K8s native semantics. Two-pass entity+relation creation (entities first, then relations).
- **D-03:** Health status uses K8s conditions directly — Pod phase (Running/Pending/Failed/Succeeded/Unknown), Deployment conditions (Available/Progressing/ReplicaFailure), Node conditions (Ready/MemoryPressure/DiskPressure). Raw but accurate representation.

### Auth & Cluster Scope
- **D-04:** Bearer token authentication — service account token stored encrypted via Fernet. Same pattern as Git PATs. User provides token + API server URL in integration config. Validate on save with lightweight API call (e.g., GET /api/v1/namespaces).
- **D-05:** Single cluster per integration config — one config = one cluster. Multiple clusters = multiple integration configs. Follows Git connector pattern.
- **D-06:** Configurable namespace filtering — integration config has optional namespace_include and namespace_exclude lists. Defaults to all namespaces if neither specified. Useful for excluding kube-system, monitoring, etc.

### Data Freshness
- **D-07:** Polling only — use existing Celery incremental polling infrastructure (Phase 3). K8s API supports resourceVersion for efficient delta fetches. No Watch API complexity in this phase.
- **D-08:** Stale entity cleanup — after full sync, mark entities not seen in this run as 'stale'. Auto-delete stale entities after configurable retention period (default 24 hours). Prevents ghost entities from deleted pods/deployments.

### Carried from Prior Phases
- BaseConnector ABC with authenticate/fetch_all/fetch_changes/get_kind (Phase 3)
- Multi-blueprint sync dispatch via `__source_kind` (Phase 4, 04-01)
- Shared blueprint + extension pattern (Phase 4, D-07)
- IntegrationService with CONNECTOR_REGISTRY and sync orchestration (Phase 3)
- CredentialEncryptor with Fernet for token storage (Phase 3)
- Partial failure tolerance with per-entity error collection (Phase 3, D-11)
- seed_blueprints() and seed_mappings() pattern in FastAPI lifespan (Phase 4, 04-01)
- Pagination helpers pattern from Phase 4

### Claude's Discretion
- Blueprint property type choices for each K8s resource field
- JQ mapping expression design for K8s API response -> entity transformation
- How to extract ownerReferences into catalog relations
- resourceVersion tracking for incremental sync
- K8s API pagination (continue token handling)
- Stale entity retention period configuration approach
- Node entity property selection (capacity, allocatable, conditions)
- Service entity properties (type, ports, selectors)

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Architecture Specification
- `idp-architecture.docx` — Sections 3.1 (Connector Architecture), 3.4 (Kubernetes Connector) for K8s-specific patterns

### Integration Framework (Phase 3-4 output)
- `backend/src/context_lake/integrations/connector/base.py` — BaseConnector ABC to extend
- `backend/src/context_lake/integrations/connector/http_client.py` — RateLimitedClient pattern (may need adaptation for K8s API)
- `backend/src/context_lake/integrations/connector/gitlab.py` — Reference connector implementation (Phase 4)
- `backend/src/context_lake/integrations/connector/github.py` — Reference connector implementation (Phase 4)
- `backend/src/context_lake/integrations/service.py` — IntegrationService with CONNECTOR_REGISTRY + multi-blueprint dispatch
- `backend/src/context_lake/integrations/blueprints/__init__.py` — Blueprint seed pattern (ALL_BLUEPRINTS, seed_blueprints)
- `backend/src/context_lake/integrations/mappings/__init__.py` — Mapping seed pattern (seed_mappings)
- `backend/src/context_lake/integrations/connector/pagination.py` — Pagination helper pattern

### Technology
- `.planning/research/STACK.md` — kubernetes Python client 31.x, httpx 0.28.x

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `BaseConnector`: ABC with authenticate/fetch_all/fetch_changes/get_kind + error recording
- `IntegrationService.register_connector()`: Register K8s connector same as GitLab/GitHub
- `seed_blueprints()` / `seed_mappings()`: Pattern for adding K8s blueprints to seed functions
- GitLab/GitHub connectors: Reference implementations showing full connector lifecycle
- `__source_kind` tagging: Multi-blueprint dispatch for entities of different types in one sync

### Established Patterns
- Connector registration at module bottom: `IntegrationService.register_connector("kubernetes", KubernetesConnector)`
- Blueprint definitions in `integrations/blueprints/` directory
- JQ mappings in `integrations/mappings/` directory
- Two-pass sync: create all entities first, then create relations
- Test fixtures in `tests/test_integrations/fixtures/` as JSON files

### Integration Points
- New connector file: `backend/src/context_lake/integrations/connector/kubernetes.py`
- New blueprint files: `backend/src/context_lake/integrations/blueprints/k8s_*.py`
- New mapping file: `backend/src/context_lake/integrations/mappings/k8s_mappings.py`
- Register in CONNECTOR_REGISTRY in service.py
- Add K8s blueprints to ALL_BLUEPRINTS in blueprints/__init__.py
- Add K8s mappings to seed_mappings() in mappings/__init__.py

</code_context>

<specifics>
## Specific Ideas

- Use the official `kubernetes` Python client (31.x) for API access — it handles authentication, pagination (continue tokens), and resource versioning natively
- ownerReferences provide a natural graph: Pod -> ReplicaSet -> Deployment -> Namespace chain
- K8s API returns resources with `metadata.resourceVersion` — use this for incremental sync (list with resourceVersion parameter)
- Stale cleanup needs a `last_seen_at` or `sync_run_id` field on entities to detect which weren't refreshed

</specifics>

<deferred>
## Deferred Ideas

- Watch API for real-time updates — significantly more complex (long-lived connections, reconnection, backpressure)
- ConfigMap/Secret/Ingress entities — lower priority for initial K8s coverage
- Multi-cluster management in a single integration config
- Kubeconfig file authentication method

</deferred>

---

*Phase: 05-kubernetes-connector*
*Context gathered: 2026-03-30*
