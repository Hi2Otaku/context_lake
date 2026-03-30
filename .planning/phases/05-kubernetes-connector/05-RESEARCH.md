# Phase 5: Kubernetes Connector - Research

**Researched:** 2026-03-30
**Domain:** Kubernetes API integration, Python kubernetes client, infrastructure entity modeling
**Confidence:** HIGH

## Summary

Phase 5 extends the BaseConnector pattern (Phase 3) to sync Kubernetes cluster state into the catalog. The connector must handle 10 resource types (Namespace, Deployment, Pod, Service, StatefulSet, DaemonSet, Job, CronJob, ReplicaSet, Node), extract ownerReference-based relations, and manage stale entity cleanup for ephemeral resources like Pods.

The official `kubernetes` Python client (31.x) is synchronous but must integrate with the async FastAPI/connector architecture. The established pattern from GitLab/GitHub connectors uses `RateLimitedClient` with httpx, but K8s has its own client with built-in auth, pagination (continue tokens), and typed response objects. The connector should use the official client directly (wrapping sync calls in `asyncio.to_thread` or `run_in_executor`) rather than raw HTTP via httpx, because the K8s API has complex auth, TLS, and response structures that the official client handles correctly.

**Primary recommendation:** Build a KubernetesConnector that wraps the official sync `kubernetes` client via `asyncio.to_thread()` for async compatibility, following the exact same `__source_kind` tagging and JQ mapping pattern as GitLab/GitHub connectors, with a two-pass entity-then-relation creation approach using ownerReferences.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- **D-01:** Full K8s resource hierarchy -- Namespace, Deployment, Pod, Service, StatefulSet, DaemonSet, Job, CronJob, ReplicaSet, Node. Maximum coverage for infrastructure queries and blast radius analysis.
- **D-02:** Relations follow K8s ownerReferences -- Pod owned by ReplicaSet, ReplicaSet owned by Deployment, Deployment in Namespace, etc. Automatic, matches K8s native semantics. Two-pass entity+relation creation (entities first, then relations).
- **D-03:** Health status uses K8s conditions directly -- Pod phase (Running/Pending/Failed/Succeeded/Unknown), Deployment conditions (Available/Progressing/ReplicaFailure), Node conditions (Ready/MemoryPressure/DiskPressure). Raw but accurate representation.
- **D-04:** Bearer token authentication -- service account token stored encrypted via Fernet. Same pattern as Git PATs. User provides token + API server URL in integration config. Validate on save with lightweight API call (e.g., GET /api/v1/namespaces).
- **D-05:** Single cluster per integration config -- one config = one cluster. Multiple clusters = multiple integration configs. Follows Git connector pattern.
- **D-06:** Configurable namespace filtering -- integration config has optional namespace_include and namespace_exclude lists. Defaults to all namespaces if neither specified. Useful for excluding kube-system, monitoring, etc.
- **D-07:** Polling only -- use existing Celery incremental polling infrastructure (Phase 3). K8s API supports resourceVersion for efficient delta fetches. No Watch API complexity in this phase.
- **D-08:** Stale entity cleanup -- after full sync, mark entities not seen in this run as 'stale'. Auto-delete stale entities after configurable retention period (default 24 hours). Prevents ghost entities from deleted pods/deployments.

### Claude's Discretion
- Blueprint property type choices for each K8s resource field
- JQ mapping expression design for K8s API response -> entity transformation
- How to extract ownerReferences into catalog relations
- resourceVersion tracking for incremental sync
- K8s API pagination (continue token handling)
- Stale entity retention period configuration approach
- Node entity property selection (capacity, allocatable, conditions)
- Service entity properties (type, ports, selectors)

### Deferred Ideas (OUT OF SCOPE)
- Watch API for real-time updates
- ConfigMap/Secret/Ingress entities
- Multi-cluster management in a single integration config
- Kubeconfig file authentication method
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| INTG-04 | Kubernetes connector syncs namespaces, deployments, pods, services, and health status | K8s Python client API methods documented below; blueprint definitions for all 10 resource types; health status extraction from conditions/phase fields; JQ mapping patterns for K8s API responses |
</phase_requirements>

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| kubernetes | 31.x | K8s API client | Official Python client. Handles auth, TLS, pagination (continue tokens), typed response objects. Locked in CLAUDE.md. Synchronous -- wrap with asyncio.to_thread(). |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| asyncio (stdlib) | 3.12+ | Async wrapping | `asyncio.to_thread()` to run sync K8s client calls in thread pool |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| kubernetes (sync) | kubernetes-asyncio | True async K8s client, but adds another dependency and CLAUDE.md specifies official client |
| kubernetes client | Raw httpx to K8s API | Loses auth handling, TLS config, typed responses, continue-token pagination |

**Installation:**
```bash
uv add "kubernetes>=31.0.0,<32.0.0"
```

**Version note:** kubernetes 31.x maps to K8s API 1.31. The package is not yet in `pyproject.toml` and must be added.

## Architecture Patterns

### Recommended Project Structure
```
backend/src/context_lake/integrations/
  connector/
    kubernetes.py           # KubernetesConnector class
  blueprints/
    k8s_namespace.py        # K8s Namespace blueprint
    k8s_deployment.py       # K8s Deployment blueprint
    k8s_pod.py              # K8s Pod blueprint
    k8s_service.py          # K8s Service blueprint
    k8s_statefulset.py      # K8s StatefulSet blueprint
    k8s_daemonset.py        # K8s DaemonSet blueprint
    k8s_job.py              # K8s Job blueprint
    k8s_cronjob.py          # K8s CronJob blueprint
    k8s_replicaset.py       # K8s ReplicaSet blueprint
    k8s_node.py             # K8s Node blueprint
    __init__.py             # Updated: add K8s blueprints to ALL_BLUEPRINTS
  mappings/
    k8s_mappings.py         # K8s JQ mapping expressions
    __init__.py             # Updated: add K8s to seed_mappings()
backend/tests/test_integrations/
  fixtures/
    k8s_namespaces.json     # Mock K8s API response data
    k8s_deployments.json
    k8s_pods.json
    k8s_services.json
    k8s_nodes.json
    k8s_statefulsets.json
    k8s_daemonsets.json
    k8s_jobs.json
    k8s_cronjobs.json
    k8s_replicasets.json
  test_k8s_connector.py    # Connector tests
  test_k8s_mappings.py     # JQ mapping tests
  test_k8s_blueprints.py   # Blueprint seed tests
```

### Pattern 1: Sync Client Wrapped in asyncio.to_thread()

**What:** The official `kubernetes` Python client is synchronous. Since BaseConnector methods are async, wrap all K8s API calls in `asyncio.to_thread()`.

**When to use:** Every K8s API call in the connector.

**Example:**
```python
import asyncio
from kubernetes import client, config

class KubernetesConnector(BaseConnector):
    async def authenticate(self) -> None:
        # Decrypt stored credentials
        encryptor = CredentialEncryptor(settings.fernet_key)
        creds = encryptor.decrypt(self.config.credentials_encrypted)

        # Configure K8s client with bearer token
        configuration = client.Configuration()
        configuration.host = creds["api_server_url"]
        configuration.api_key = {"authorization": f"Bearer {creds['token']}"}
        configuration.verify_ssl = creds.get("verify_ssl", True)
        if not configuration.verify_ssl:
            configuration.ssl_ca_cert = None
        elif creds.get("ca_cert"):
            # Write CA cert to temp file if provided
            configuration.ssl_ca_cert = creds["ca_cert"]

        api_client = client.ApiClient(configuration)
        self._core_v1 = client.CoreV1Api(api_client)
        self._apps_v1 = client.AppsV1Api(api_client)
        self._batch_v1 = client.BatchV1Api(api_client)

        # Validate token with lightweight call
        await asyncio.to_thread(self._core_v1.list_namespace, limit=1)

    async def _list_all_namespaces(self) -> list[dict]:
        """Fetch all namespaces with continue-token pagination."""
        items = []
        _continue = None
        while True:
            kwargs = {"limit": 100}
            if _continue:
                kwargs["_continue"] = _continue
            result = await asyncio.to_thread(
                self._core_v1.list_namespace, **kwargs
            )
            items.extend(result.items)
            _continue = result.metadata._continue
            if not _continue:
                break
        return [self._serialize_resource(ns, "namespace") for ns in items]
```

### Pattern 2: Resource Serialization to Dict for JQ

**What:** K8s client returns typed V1-objects. Convert to plain dicts for JQ mapping, preserving ownerReferences.

**Example:**
```python
def _serialize_resource(self, resource, source_kind: str) -> dict:
    """Convert K8s typed object to dict for JQ mapping."""
    data = resource.to_dict()
    data["__source_kind"] = source_kind
    return data
```

The `to_dict()` method is built into every K8s client model. It recursively converts nested objects. Key: field names become snake_case (e.g., `owner_references` not `ownerReferences`).

### Pattern 3: Namespace Filtering

**What:** Apply include/exclude namespace lists before fetching namespaced resources.

**Example:**
```python
def _filter_namespaces(self, namespaces: list[str]) -> list[str]:
    sync_state = self.config.sync_state or {}
    include = sync_state.get("namespace_include")
    exclude = sync_state.get("namespace_exclude", [])

    if include:
        namespaces = [ns for ns in namespaces if ns in include]
    namespaces = [ns for ns in namespaces if ns not in exclude]
    return namespaces
```

### Pattern 4: Two-Pass Entity + Relation Creation via ownerReferences

**What:** First pass creates all entities. Second pass creates relations by resolving ownerReferences stored in entity properties.

**Why:** Relations reference entity identifiers that may not exist yet during first pass. The integration service's `execute_sync()` handles entity creation. Relations from ownerReferences need to be emitted as separate relation records or embedded in entity properties for the service to process.

**Implementation approach:** Include `__owner_refs` metadata in the raw record. The JQ mapping can extract the owner reference identifier into a relations field. The IntegrationService or a post-sync step creates the relation records.

**Note:** The current `execute_sync()` in `service.py` does NOT have relation creation logic -- it only upserts entities. Relation creation from ownerReferences will need to be added as a post-processing step after entity upsert, or as an extension to execute_sync.

### Pattern 5: Continue Token Pagination

**What:** K8s API returns paginated results with a `continue` token in response metadata.

**Example:**
```python
async def _list_with_pagination(self, api_call, **kwargs) -> list:
    """Generic paginated K8s API list call."""
    items = []
    _continue = None
    while True:
        call_kwargs = {**kwargs, "limit": 100}
        if _continue:
            call_kwargs["_continue"] = _continue
        result = await asyncio.to_thread(api_call, **call_kwargs)
        items.extend(result.items)
        _continue = result.metadata._continue
        if not _continue:
            break
    return items
```

### Pattern 6: Stale Entity Cleanup

**What:** After a full sync, entities that were NOT seen in this sync run should be marked stale and eventually deleted.

**Implementation approach:** Use a `sync_run_id` or timestamp approach:
1. Before sync starts, record the current timestamp
2. Each upserted entity gets its `updated_at` refreshed
3. After sync completes, query for entities of K8s blueprint types where `updated_at` < sync start time
4. Mark those as stale (could add a `stale` property or handle via retention)
5. Delete entities that have been stale for > retention period (default 24h)

**Note:** The entity model already has `updated_at` which gets refreshed on upsert. This is the simplest mechanism -- no schema changes needed.

### Anti-Patterns to Avoid
- **Using kubernetes-asyncio instead of official client:** CLAUDE.md specifies kubernetes 31.x. Use asyncio.to_thread() wrapper instead.
- **Fetching all resources in one giant call:** Paginate with continue tokens. Clusters can have thousands of pods.
- **Hard-coding namespace list:** Always use the configurable include/exclude pattern from D-06.
- **Creating relations during entity creation:** Two-pass approach (D-02) -- entities first, then relations.
- **Ignoring K8s API errors for individual resources:** Use `record_error()` pattern from BaseConnector for partial failure tolerance.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| K8s API authentication | Custom HTTP auth logic | kubernetes.client.Configuration with api_key | TLS, cert handling, token refresh edge cases |
| K8s API pagination | Manual URL construction | Client's `_continue` parameter + `limit` | Server-managed continue tokens with expiry |
| K8s object serialization | Manual field extraction | `resource.to_dict()` | Every K8s model has this; handles nested objects and datetime serialization |
| K8s API versioning | Multiple API endpoint URLs | CoreV1Api, AppsV1Api, BatchV1Api | Client maps resource types to correct API groups automatically |

**Key insight:** The K8s Python client handles the hardest parts (auth, TLS, API versioning, object typing). The connector's job is orchestration -- which resources to fetch, how to filter, how to tag with `__source_kind`, and how to emit ownerReferences for relation creation.

## Common Pitfalls

### Pitfall 1: K8s Client is Synchronous in Async Context
**What goes wrong:** Blocking the FastAPI event loop by calling K8s client methods directly.
**Why it happens:** The official `kubernetes` Python client uses `urllib3` (synchronous).
**How to avoid:** Wrap ALL K8s client calls in `asyncio.to_thread()`.
**Warning signs:** Slow response times across entire application during sync.

### Pitfall 2: to_dict() Field Name Case Mismatch
**What goes wrong:** JQ expressions reference `ownerReferences` but `to_dict()` produces `owner_references` (snake_case).
**Why it happens:** Python client converts camelCase K8s API fields to snake_case.
**How to avoid:** Write JQ expressions targeting snake_case field names from `to_dict()` output, not the raw K8s API JSON.
**Warning signs:** JQ expressions return null for fields that should have values.

### Pitfall 3: Pod Volume Explosion
**What goes wrong:** Syncing all pods in a large cluster produces thousands of entities, overwhelming the catalog.
**Why it happens:** Pods are ephemeral -- a busy cluster creates/destroys hundreds per hour.
**How to avoid:** Namespace filtering (D-06) is critical. Stale cleanup (D-08) prevents accumulation. Consider only syncing non-terminated pods (phase != Succeeded/Failed for Jobs).
**Warning signs:** Entity count growing unboundedly, slow sync times.

### Pitfall 4: resourceVersion for Incremental Sync is Complex
**What goes wrong:** Using resourceVersion from list calls for incremental sync is fragile. The server may return 410 ResourceExpired if the version is too old.
**Why it happens:** K8s resource versions expire after 5-15 minutes. Polling intervals are typically longer.
**How to avoid:** For polling-based incremental sync, do NOT rely on resourceVersion. Instead, do a full list and compare against existing entities. Or use timestamps from resource metadata (creation_timestamp, but there is no universal "last_modified" field in K8s). Safest approach: always do a full list but make upsert idempotent (which it already is).
**Warning signs:** 410 errors in logs, missing entity updates.

### Pitfall 5: Namespace Scope vs Cluster Scope Resources
**What goes wrong:** Using `list_namespaced_X` for cluster-scoped resources (Nodes, Namespaces) which don't belong to a namespace.
**Why it happens:** Not all K8s resources are namespaced.
**How to avoid:** Use `list_namespace()` and `list_node()` (no namespace param) for cluster-scoped resources. Use `list_namespaced_pod()`, `list_namespaced_deployment()` etc. for namespaced resources.
**Warning signs:** API errors about invalid namespace parameter.

### Pitfall 6: Continue Token Expiry During Large Syncs
**What goes wrong:** The continue token from a list call expires (5-15 min) before the next page is fetched, if processing is slow between pages.
**Why it happens:** Processing entities between pagination calls delays the next API request.
**How to avoid:** Fetch ALL pages first (collect items), THEN process. Don't interleave fetching and processing.
**Warning signs:** 410 ResourceExpired errors during pagination.

### Pitfall 7: ReplicaSet Noise
**What goes wrong:** Old ReplicaSets from previous Deployment revisions clutter the catalog.
**Why it happens:** K8s keeps old ReplicaSets for rollback. A Deployment with 10 revisions has 10 ReplicaSets.
**How to avoid:** Filter ReplicaSets to only include those with `.spec.replicas > 0` (active ones), or include all but mark inactive ones clearly.
**Warning signs:** Many more ReplicaSet entities than Deployments.

## Code Examples

### K8s API Methods by Resource Type

| Resource | API Class | List All | List Namespaced | Cluster-scoped? |
|----------|-----------|----------|-----------------|-----------------|
| Namespace | CoreV1Api | `list_namespace()` | N/A | Yes |
| Node | CoreV1Api | `list_node()` | N/A | Yes |
| Pod | CoreV1Api | `list_pod_for_all_namespaces()` | `list_namespaced_pod(ns)` | No |
| Service | CoreV1Api | `list_service_for_all_namespaces()` | `list_namespaced_service(ns)` | No |
| Deployment | AppsV1Api | `list_deployment_for_all_namespaces()` | `list_namespaced_deployment(ns)` | No |
| StatefulSet | AppsV1Api | `list_stateful_set_for_all_namespaces()` | `list_namespaced_stateful_set(ns)` | No |
| DaemonSet | AppsV1Api | `list_daemon_set_for_all_namespaces()` | `list_namespaced_daemon_set(ns)` | No |
| ReplicaSet | AppsV1Api | `list_replica_set_for_all_namespaces()` | `list_namespaced_replica_set(ns)` | No |
| Job | BatchV1Api | `list_job_for_all_namespaces()` | `list_namespaced_job(ns)` | No |
| CronJob | BatchV1Api | `list_cron_job_for_all_namespaces()` | `list_namespaced_cron_job(ns)` | No |

### Recommended Fetch Strategy

For namespaced resources, iterate filtered namespaces and call `list_namespaced_X(ns)` per namespace. This naturally applies namespace filtering and avoids fetching from excluded namespaces.

```python
async def _fetch_namespaced_resources(self) -> list[dict]:
    """Fetch all namespaced resources from filtered namespaces."""
    records = []
    namespaces = await self._get_filtered_namespaces()

    for ns in namespaces:
        # Deployments
        deployments = await self._list_with_pagination(
            self._apps_v1.list_namespaced_deployment, namespace=ns
        )
        for d in deployments:
            records.append(self._serialize_resource(d, "k8s_deployment"))

        # Pods
        pods = await self._list_with_pagination(
            self._core_v1.list_namespaced_pod, namespace=ns
        )
        for p in pods:
            records.append(self._serialize_resource(p, "k8s_pod"))

        # ... etc for each resource type

    return records
```

### ownerReferences Extraction for Relations

K8s `to_dict()` produces ownerReferences like:
```python
{
    "metadata": {
        "name": "my-pod-abc123",
        "namespace": "default",
        "owner_references": [
            {
                "api_version": "apps/v1",
                "kind": "ReplicaSet",
                "name": "my-deploy-6d4f5b7c8",
                "uid": "abc-123-def",
                "controller": True
            }
        ]
    }
}
```

JQ mapping can extract this into a relation-friendly format:
```jq
{
  identifier: ("k8s-pod-" + .metadata.namespace + "-" + .metadata.name),
  title: .metadata.name,
  owner: ["system"],
  properties: { ... },
  __owner_refs: [
    .metadata.owner_references[]? | {
      kind: .kind,
      name: .name,
      namespace: (if .kind == "Node" then null else $namespace end)
    }
  ]
}
```

### Blueprint Definition Pattern (K8s Deployment Example)

```python
K8S_DEPLOYMENT_BLUEPRINT = {
    "identifier": "k8s-deployment",
    "title": "Kubernetes Deployment",
    "description": "A Kubernetes Deployment managing ReplicaSets and Pods",
    "schema": {
        "properties": {
            "namespace": {"type": "string", "title": "Namespace"},
            "cluster": {"type": "string", "title": "Cluster"},
            "replicas_desired": {"type": "number", "title": "Desired Replicas"},
            "replicas_ready": {"type": "number", "title": "Ready Replicas"},
            "replicas_available": {"type": "number", "title": "Available Replicas"},
            "strategy": {"type": "string", "title": "Update Strategy", "enum": ["RollingUpdate", "Recreate"]},
            "conditions": {"type": "array", "title": "Conditions"},
            "labels": {"type": "object", "title": "Labels"},
            "created_at": {"type": "string", "format": "datetime", "title": "Created At"},
        },
        "required": ["namespace"],
    },
    "relations": {
        "namespace": {
            "target": "k8s-namespace",
            "title": "Namespace",
            "required": True,
            "on_delete": "CASCADE",
        },
    },
}
```

### Entity Identifier Convention

Use a consistent naming pattern for K8s entity identifiers:
- Namespace: `k8s-ns-{cluster}-{name}`
- Deployment: `k8s-deploy-{cluster}-{namespace}-{name}`
- Pod: `k8s-pod-{cluster}-{namespace}-{name}`
- Service: `k8s-svc-{cluster}-{namespace}-{name}`
- Node: `k8s-node-{cluster}-{name}`

Where `{cluster}` comes from the integration config identifier to support multi-cluster via multiple integrations (D-05).

### Health Status Extraction (D-03)

**Pod phase:** Direct field: `status.phase` -- one of Running, Pending, Failed, Succeeded, Unknown.

**Deployment conditions:** Array of conditions, each with `type`, `status`, `reason`:
```python
# From to_dict()
conditions = deployment["status"]["conditions"]  # list of dicts
# Available condition: type="Available", status="True"/"False"
# Progressing condition: type="Progressing", status="True"/"False"
# ReplicaFailure: type="ReplicaFailure", status="True"/"False"
```

**Node conditions:** Similar array: Ready, MemoryPressure, DiskPressure, PIDPressure, NetworkUnavailable.

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| kubeconfig file loading | Bearer token in API config | Always available | Simpler for service accounts, no file management |
| Watch API for real-time | Polling with resourceVersion | N/A (both valid) | Polling is simpler; Watch deferred per D-07 |
| kubernetes-asyncio for async | asyncio.to_thread() with sync client | Python 3.9+ | Avoids extra dependency; official client gets updates faster |

## Open Questions

1. **Relation creation mechanism in execute_sync()**
   - What we know: execute_sync() currently only upserts entities; it has no relation creation step.
   - What's unclear: How to create relations from ownerReferences after entities exist.
   - Recommendation: Add a post-entity-processing loop in execute_sync that extracts `__owner_refs` from mapped records and creates relations via EntityService. This is a small extension to the existing sync flow. Alternatively, include relation identifiers in entity properties and create relations as a second pass within the connector's sync orchestration.

2. **Stale entity cleanup timing**
   - What we know: Updated_at gets refreshed on upsert. Entities not seen in a sync keep old timestamps.
   - What's unclear: Where to put the cleanup logic -- in execute_sync(), as a separate Celery task, or in the connector itself.
   - Recommendation: Add cleanup as a post-sync step in execute_sync() -- query entities by K8s blueprint types where updated_at < sync_start_time, delete those older than retention period.

3. **resourceVersion for incremental sync feasibility**
   - What we know: K8s resource versions expire after 5-15 minutes. Polling intervals are typically 5-30 minutes.
   - What's unclear: Whether resourceVersion-based incremental sync is reliable enough for polling.
   - Recommendation: For fetch_changes(), just do a full list (same as fetch_all) since K8s resources don't have a "modified_since" filter. Incremental benefit comes from the upsert being idempotent -- unchanged entities just get updated_at refreshed. This matches how GitHub connector handles incremental (fetches all, filters client-side).

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| kubernetes (pip) | K8s API access | Not installed | -- | Must be added to pyproject.toml |
| K8s cluster | Testing | Unknown | -- | Mock K8s API responses in tests (same pattern as GitLab/GitHub) |

**Missing dependencies with no fallback:**
- `kubernetes` pip package must be added to pyproject.toml dependencies

**Missing dependencies with fallback:**
- No actual K8s cluster needed for tests -- use mocked responses following the GitLab/GitHub test pattern

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 9.x + pytest-asyncio 0.24.x |
| Config file | `backend/pyproject.toml` [tool.pytest.ini_options] |
| Quick run command | `cd backend && python -m pytest tests/test_integrations/test_k8s_connector.py -x` |
| Full suite command | `cd backend && python -m pytest tests/ -x` |

### Phase Requirements -> Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| INTG-04a | K8s connector authenticates with bearer token | unit | `pytest tests/test_integrations/test_k8s_connector.py::test_authenticate -x` | No -- Wave 0 |
| INTG-04b | Connector fetches all 10 resource types | unit | `pytest tests/test_integrations/test_k8s_connector.py::test_fetch_all -x` | No -- Wave 0 |
| INTG-04c | Namespace filtering (include/exclude) works | unit | `pytest tests/test_integrations/test_k8s_connector.py::test_namespace_filtering -x` | No -- Wave 0 |
| INTG-04d | ownerReferences extracted for relations | unit | `pytest tests/test_integrations/test_k8s_connector.py::test_owner_references -x` | No -- Wave 0 |
| INTG-04e | Health status extracted from conditions/phase | unit | `pytest tests/test_integrations/test_k8s_connector.py::test_health_status -x` | No -- Wave 0 |
| INTG-04f | JQ mappings transform K8s responses to entities | unit | `pytest tests/test_integrations/test_k8s_mappings.py -x` | No -- Wave 0 |
| INTG-04g | K8s blueprints are valid and seedable | unit | `pytest tests/test_integrations/test_k8s_blueprints.py -x` | No -- Wave 0 |
| INTG-04h | Stale entity cleanup after full sync | unit | `pytest tests/test_integrations/test_k8s_connector.py::test_stale_cleanup -x` | No -- Wave 0 |
| INTG-04i | Continue token pagination works | unit | `pytest tests/test_integrations/test_k8s_connector.py::test_pagination -x` | No -- Wave 0 |

### Sampling Rate
- **Per task commit:** `cd backend && python -m pytest tests/test_integrations/test_k8s_connector.py tests/test_integrations/test_k8s_mappings.py -x`
- **Per wave merge:** `cd backend && python -m pytest tests/ -x`
- **Phase gate:** Full suite green before `/gsd:verify-work`

### Wave 0 Gaps
- [ ] `tests/test_integrations/test_k8s_connector.py` -- covers INTG-04a through INTG-04e, INTG-04h, INTG-04i
- [ ] `tests/test_integrations/test_k8s_mappings.py` -- covers INTG-04f
- [ ] `tests/test_integrations/test_k8s_blueprints.py` -- covers INTG-04g
- [ ] `tests/test_integrations/fixtures/k8s_*.json` -- mock K8s API response fixtures (10 files)
- [ ] `kubernetes` package added to pyproject.toml

## Sources

### Primary (HIGH confidence)
- Official kubernetes Python client GitHub: https://github.com/kubernetes-client/python -- API methods, Configuration setup, pagination
- Kubernetes API docs CoreV1Api: https://github.com/kubernetes-client/python/blob/master/kubernetes/docs/CoreV1Api.md
- Kubernetes ownerReferences docs: https://kubernetes.io/docs/concepts/overview/working-with-objects/owners-dependents/

### Secondary (MEDIUM confidence)
- kubernetes-asyncio as alternative: https://github.com/tomplus/kubernetes_asyncio -- confirmed async K8s client exists but not needed
- Bearer token auth pattern: https://kubernetes.io/docs/reference/access-authn-authz/authentication/
- Martin Heinz K8s Python automation: https://martinheinz.dev/blog/73 -- practical examples

### Tertiary (LOW confidence)
- resourceVersion behavior for incremental sync: community reports of expiry issues, approach may not be reliable for polling intervals > 5min

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH -- kubernetes 31.x is specified in CLAUDE.md, well-documented
- Architecture: HIGH -- follows established GitLab/GitHub connector patterns exactly
- Pitfalls: HIGH -- K8s API pagination, sync/async mismatch, and stale entity concerns are well-documented
- Relations via ownerReferences: MEDIUM -- the mechanism is clear but the execute_sync extension for relation creation needs implementation design

**Research date:** 2026-03-30
**Valid until:** 2026-04-30 (stable domain, K8s API changes slowly)
