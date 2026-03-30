# Phase 5: Kubernetes Connector - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-03-30
**Phase:** 05-kubernetes-connector
**Areas discussed:** Entity types & relations, Auth & cluster scope, Data freshness

---

## Entity Types & Relations

### K8s resource types

| Option | Description | Selected |
|--------|-------------|----------|
| Core workloads | Namespace, Deployment, Pod, Service — the 4 in phase goal | |
| Core + config | Above plus ConfigMap, Secret (metadata), Ingress | |
| Full hierarchy | Core + StatefulSet, DaemonSet, Job, CronJob, ReplicaSet, Node | ✓ |

**User's choice:** Full hierarchy
**Notes:** Maximum coverage for infrastructure queries.

### Relation modeling

| Option | Description | Selected |
|--------|-------------|----------|
| Owner references | Follow K8s ownerReferences for ownership chain | ✓ |
| Flat namespace grouping | All resources belong to Namespace only | |
| Owner refs + label selectors | Owner refs PLUS Service->Pod via label matching | |

**User's choice:** Owner references
**Notes:** Matches K8s native semantics. Two-pass create (entities then relations).

### Health status representation

| Option | Description | Selected |
|--------|-------------|----------|
| Condition-based | Map K8s conditions directly (Pod phase, Deployment conditions, Node Ready) | ✓ |
| Simplified traffic light | Derive single healthy/degraded/unhealthy status | |
| Both | Raw conditions + derived summary field | |

**User's choice:** Condition-based
**Notes:** Raw but accurate. Preserves nuance for detailed views.

---

## Auth & Cluster Scope

### Authentication method

| Option | Description | Selected |
|--------|-------------|----------|
| Bearer token | Service account token, encrypted via Fernet | ✓ |
| Kubeconfig file | Upload/reference kubeconfig. Multiple auth methods. | |
| Both | Bearer token primary, kubeconfig advanced | |

**User's choice:** Bearer token
**Notes:** Same pattern as Git PATs. Validate on save.

### Cluster scope

| Option | Description | Selected |
|--------|-------------|----------|
| Single cluster | One integration config = one cluster | ✓ |
| Multi-cluster | One config manages multiple clusters | |

**User's choice:** Single cluster
**Notes:** Follows Git connector pattern.

### Namespace filtering

| Option | Description | Selected |
|--------|-------------|----------|
| Configurable include/exclude | Optional namespace_include/exclude lists | ✓ |
| All namespaces always | Sync everything | |
| You decide | Claude picks | |

**User's choice:** Configurable include/exclude
**Notes:** Defaults to all if neither specified.

---

## Data Freshness

### Sync mechanism

| Option | Description | Selected |
|--------|-------------|----------|
| Polling only | Use existing Celery incremental polling. resourceVersion for deltas. | ✓ |
| Watch API real-time | Near-real-time via Watch API. More complex. | |
| Polling now, watch later | Polling this phase, Watch deferred. | |

**User's choice:** Polling only
**Notes:** No Watch API complexity in this phase.

### Stale entity cleanup

| Option | Description | Selected |
|--------|-------------|----------|
| Mark stale + cleanup | Mark unseen entities as stale, auto-delete after retention period | ✓ |
| Full sync replaces all | Delete all K8s entities then re-create from current state | |
| No cleanup | Never auto-delete, manual cleanup | |

**User's choice:** Mark stale + cleanup
**Notes:** Default 24-hour retention. Prevents ghost entities.

---

## Claude's Discretion

- Blueprint property type choices per K8s resource field
- JQ mapping design for K8s API responses
- ownerReference extraction into catalog relations
- resourceVersion tracking for incremental sync
- K8s API continue token pagination
- Stale retention period configuration approach
- Node/Service property selection

## Deferred Ideas

- Watch API for real-time updates
- ConfigMap/Secret/Ingress entities
- Multi-cluster management
- Kubeconfig file authentication
