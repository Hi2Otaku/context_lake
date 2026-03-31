"""Tests verifying Kubernetes JQ mappings produce valid entity shapes."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from context_lake.integrations.mapping_engine import MappingEngine
from context_lake.integrations.mappings.k8s_mappings import K8S_MAPPINGS

FIXTURES = Path(__file__).parent / "fixtures"
CLUSTER = "test-cluster"


def _load_fixture(name: str):
    return json.loads((FIXTURES / name).read_text())


def _inject_cluster(record: dict) -> dict:
    """Inject __cluster field as the connector would."""
    return {**record, "__cluster": CLUSTER}


@pytest.fixture
def engine():
    return MappingEngine()


class TestAllK8sMappingsCompile:
    """Tests that all K8s JQ mapping expressions compile without error."""

    @pytest.mark.parametrize("source_kind", list(K8S_MAPPINGS.keys()))
    def test_jq_compiles(self, source_kind, engine):
        expr = K8S_MAPPINGS[source_kind]["jq_expression"]
        compiled = engine.compile(expr)
        assert compiled is not None

    def test_all_10_source_kinds_present(self):
        expected = {
            "k8s_namespace", "k8s_node", "k8s_deployment", "k8s_pod",
            "k8s_service", "k8s_statefulset", "k8s_daemonset",
            "k8s_job", "k8s_cronjob", "k8s_replicaset",
        }
        assert set(K8S_MAPPINGS.keys()) == expected


class TestNamespaceMapping:
    """Tests for namespace JQ mapping."""

    def test_identifier_format(self, engine):
        items = _load_fixture("k8s_namespaces.json")
        expr = K8S_MAPPINGS["k8s_namespace"]["jq_expression"]
        entity = engine.transform(expr, _inject_cluster(items[0]))[0]
        assert entity["identifier"] == "k8s-ns-test-cluster-default"

    def test_has_required_keys(self, engine):
        items = _load_fixture("k8s_namespaces.json")
        expr = K8S_MAPPINGS["k8s_namespace"]["jq_expression"]
        entity = engine.transform(expr, _inject_cluster(items[0]))[0]
        assert "identifier" in entity
        assert "title" in entity
        assert "owner" in entity
        assert "properties" in entity
        assert entity["owner"] == ["system"]

    def test_status_phase(self, engine):
        items = _load_fixture("k8s_namespaces.json")
        expr = K8S_MAPPINGS["k8s_namespace"]["jq_expression"]
        entity = engine.transform(expr, _inject_cluster(items[0]))[0]
        assert entity["properties"]["status_phase"] == "Active"


class TestNodeMapping:
    """Tests for node JQ mapping."""

    def test_identifier_format(self, engine):
        items = _load_fixture("k8s_nodes.json")
        expr = K8S_MAPPINGS["k8s_node"]["jq_expression"]
        entity = engine.transform(expr, _inject_cluster(items[0]))[0]
        assert entity["identifier"] == "k8s-node-test-cluster-node-1"

    def test_conditions_extracted(self, engine):
        items = _load_fixture("k8s_nodes.json")
        expr = K8S_MAPPINGS["k8s_node"]["jq_expression"]
        entity = engine.transform(expr, _inject_cluster(items[0]))[0]
        conditions = entity["properties"]["conditions"]
        assert len(conditions) == 4
        assert conditions[0]["type"] == "Ready"

    def test_capacity_fields(self, engine):
        items = _load_fixture("k8s_nodes.json")
        expr = K8S_MAPPINGS["k8s_node"]["jq_expression"]
        entity = engine.transform(expr, _inject_cluster(items[0]))[0]
        assert entity["properties"]["capacity_cpu"] == "4"
        assert entity["properties"]["capacity_memory"] == "16384Mi"

    def test_node_info_fields(self, engine):
        items = _load_fixture("k8s_nodes.json")
        expr = K8S_MAPPINGS["k8s_node"]["jq_expression"]
        entity = engine.transform(expr, _inject_cluster(items[0]))[0]
        assert entity["properties"]["os_image"] == "Ubuntu 22.04.3 LTS"
        assert entity["properties"]["kubelet_version"] == "v1.29.2"

    def test_has_required_keys(self, engine):
        items = _load_fixture("k8s_nodes.json")
        expr = K8S_MAPPINGS["k8s_node"]["jq_expression"]
        entity = engine.transform(expr, _inject_cluster(items[0]))[0]
        assert entity["owner"] == ["system"]
        assert entity["properties"]["cluster"] == CLUSTER


class TestDeploymentMapping:
    """Tests for deployment JQ mapping."""

    def test_identifier_format(self, engine):
        items = _load_fixture("k8s_deployments.json")
        expr = K8S_MAPPINGS["k8s_deployment"]["jq_expression"]
        entity = engine.transform(expr, _inject_cluster(items[0]))[0]
        assert entity["identifier"] == "k8s-deploy-test-cluster-production-backend-api"

    def test_conditions_extracted(self, engine):
        items = _load_fixture("k8s_deployments.json")
        expr = K8S_MAPPINGS["k8s_deployment"]["jq_expression"]
        entity = engine.transform(expr, _inject_cluster(items[0]))[0]
        conditions = entity["properties"]["conditions"]
        assert len(conditions) == 2
        assert conditions[0]["type"] == "Available"

    def test_replicas(self, engine):
        items = _load_fixture("k8s_deployments.json")
        expr = K8S_MAPPINGS["k8s_deployment"]["jq_expression"]
        entity = engine.transform(expr, _inject_cluster(items[0]))[0]
        assert entity["properties"]["replicas_desired"] == 3
        assert entity["properties"]["replicas_ready"] == 3

    def test_strategy(self, engine):
        items = _load_fixture("k8s_deployments.json")
        expr = K8S_MAPPINGS["k8s_deployment"]["jq_expression"]
        entity = engine.transform(expr, _inject_cluster(items[0]))[0]
        assert entity["properties"]["strategy"] == "RollingUpdate"

    def test_owner_refs_extracted(self, engine):
        items = _load_fixture("k8s_deployments.json")
        expr = K8S_MAPPINGS["k8s_deployment"]["jq_expression"]
        entity = engine.transform(expr, _inject_cluster(items[0]))[0]
        assert "__owner_refs" in entity
        assert isinstance(entity["__owner_refs"], list)


class TestPodMapping:
    """Tests for pod JQ mapping."""

    def test_identifier_format(self, engine):
        items = _load_fixture("k8s_pods.json")
        expr = K8S_MAPPINGS["k8s_pod"]["jq_expression"]
        entity = engine.transform(expr, _inject_cluster(items[0]))[0]
        assert entity["identifier"].startswith("k8s-pod-test-cluster-production-")

    def test_phase_extracted(self, engine):
        items = _load_fixture("k8s_pods.json")
        expr = K8S_MAPPINGS["k8s_pod"]["jq_expression"]
        entity = engine.transform(expr, _inject_cluster(items[0]))[0]
        assert entity["properties"]["phase"] == "Running"

    def test_node_name(self, engine):
        items = _load_fixture("k8s_pods.json")
        expr = K8S_MAPPINGS["k8s_pod"]["jq_expression"]
        entity = engine.transform(expr, _inject_cluster(items[0]))[0]
        assert entity["properties"]["node_name"] == "node-1"

    def test_restart_count(self, engine):
        items = _load_fixture("k8s_pods.json")
        expr = K8S_MAPPINGS["k8s_pod"]["jq_expression"]
        entity = engine.transform(expr, _inject_cluster(items[0]))[0]
        # api container: 0 + sidecar: 1 = 1
        assert entity["properties"]["restart_count"] == 1

    def test_container_count(self, engine):
        items = _load_fixture("k8s_pods.json")
        expr = K8S_MAPPINGS["k8s_pod"]["jq_expression"]
        entity = engine.transform(expr, _inject_cluster(items[0]))[0]
        assert entity["properties"]["container_count"] == 2

    def test_ready_containers(self, engine):
        items = _load_fixture("k8s_pods.json")
        expr = K8S_MAPPINGS["k8s_pod"]["jq_expression"]
        entity = engine.transform(expr, _inject_cluster(items[0]))[0]
        assert entity["properties"]["ready_containers"] == 2

    def test_owner_refs_from_replicaset(self, engine):
        items = _load_fixture("k8s_pods.json")
        expr = K8S_MAPPINGS["k8s_pod"]["jq_expression"]
        entity = engine.transform(expr, _inject_cluster(items[0]))[0]
        assert len(entity["__owner_refs"]) == 1
        assert entity["__owner_refs"][0]["kind"] == "ReplicaSet"

    def test_has_required_keys(self, engine):
        items = _load_fixture("k8s_pods.json")
        expr = K8S_MAPPINGS["k8s_pod"]["jq_expression"]
        entity = engine.transform(expr, _inject_cluster(items[0]))[0]
        assert entity["owner"] == ["system"]
        assert "identifier" in entity
        assert "title" in entity
        assert "properties" in entity


class TestServiceMapping:
    """Tests for service JQ mapping."""

    def test_identifier_format(self, engine):
        items = _load_fixture("k8s_services.json")
        expr = K8S_MAPPINGS["k8s_service"]["jq_expression"]
        entity = engine.transform(expr, _inject_cluster(items[0]))[0]
        assert entity["identifier"] == "k8s-svc-test-cluster-production-backend-api-svc"

    def test_service_type(self, engine):
        items = _load_fixture("k8s_services.json")
        expr = K8S_MAPPINGS["k8s_service"]["jq_expression"]
        entity = engine.transform(expr, _inject_cluster(items[0]))[0]
        assert entity["properties"]["service_type"] == "ClusterIP"

    def test_ports(self, engine):
        items = _load_fixture("k8s_services.json")
        expr = K8S_MAPPINGS["k8s_service"]["jq_expression"]
        entity = engine.transform(expr, _inject_cluster(items[0]))[0]
        assert len(entity["properties"]["ports"]) == 1


class TestStatefulSetMapping:
    """Tests for statefulset JQ mapping."""

    def test_identifier_format(self, engine):
        items = _load_fixture("k8s_statefulsets.json")
        expr = K8S_MAPPINGS["k8s_statefulset"]["jq_expression"]
        entity = engine.transform(expr, _inject_cluster(items[0]))[0]
        assert entity["identifier"] == "k8s-sts-test-cluster-production-postgres"

    def test_service_name(self, engine):
        items = _load_fixture("k8s_statefulsets.json")
        expr = K8S_MAPPINGS["k8s_statefulset"]["jq_expression"]
        entity = engine.transform(expr, _inject_cluster(items[0]))[0]
        assert entity["properties"]["service_name"] == "postgres-headless"

    def test_has_required_keys(self, engine):
        items = _load_fixture("k8s_statefulsets.json")
        expr = K8S_MAPPINGS["k8s_statefulset"]["jq_expression"]
        entity = engine.transform(expr, _inject_cluster(items[0]))[0]
        assert entity["owner"] == ["system"]


class TestDaemonSetMapping:
    """Tests for daemonset JQ mapping."""

    def test_identifier_format(self, engine):
        items = _load_fixture("k8s_daemonsets.json")
        expr = K8S_MAPPINGS["k8s_daemonset"]["jq_expression"]
        entity = engine.transform(expr, _inject_cluster(items[0]))[0]
        assert entity["identifier"] == "k8s-ds-test-cluster-kube-system-fluentd"

    def test_scheduling_fields(self, engine):
        items = _load_fixture("k8s_daemonsets.json")
        expr = K8S_MAPPINGS["k8s_daemonset"]["jq_expression"]
        entity = engine.transform(expr, _inject_cluster(items[0]))[0]
        assert entity["properties"]["desired_number_scheduled"] == 3
        assert entity["properties"]["number_ready"] == 3


class TestJobMapping:
    """Tests for job JQ mapping."""

    def test_identifier_format(self, engine):
        items = _load_fixture("k8s_jobs.json")
        expr = K8S_MAPPINGS["k8s_job"]["jq_expression"]
        entity = engine.transform(expr, _inject_cluster(items[0]))[0]
        assert entity["identifier"] == "k8s-job-test-cluster-production-db-migration-v5"

    def test_conditions_extracted(self, engine):
        items = _load_fixture("k8s_jobs.json")
        expr = K8S_MAPPINGS["k8s_job"]["jq_expression"]
        entity = engine.transform(expr, _inject_cluster(items[0]))[0]
        assert len(entity["properties"]["conditions"]) == 1
        assert entity["properties"]["conditions"][0]["type"] == "Complete"

    def test_completion_fields(self, engine):
        items = _load_fixture("k8s_jobs.json")
        expr = K8S_MAPPINGS["k8s_job"]["jq_expression"]
        entity = engine.transform(expr, _inject_cluster(items[0]))[0]
        assert entity["properties"]["succeeded"] == 1
        assert entity["properties"]["failed"] == 0

    def test_owner_refs(self, engine):
        items = _load_fixture("k8s_jobs.json")
        expr = K8S_MAPPINGS["k8s_job"]["jq_expression"]
        entity = engine.transform(expr, _inject_cluster(items[1]))[0]
        assert len(entity["__owner_refs"]) == 1
        assert entity["__owner_refs"][0]["kind"] == "CronJob"


class TestCronJobMapping:
    """Tests for cronjob JQ mapping."""

    def test_identifier_format(self, engine):
        items = _load_fixture("k8s_cronjobs.json")
        expr = K8S_MAPPINGS["k8s_cronjob"]["jq_expression"]
        entity = engine.transform(expr, _inject_cluster(items[0]))[0]
        assert entity["identifier"] == "k8s-cj-test-cluster-production-data-export"

    def test_schedule(self, engine):
        items = _load_fixture("k8s_cronjobs.json")
        expr = K8S_MAPPINGS["k8s_cronjob"]["jq_expression"]
        entity = engine.transform(expr, _inject_cluster(items[0]))[0]
        assert entity["properties"]["schedule"] == "0 0 * * *"

    def test_active_jobs_count(self, engine):
        items = _load_fixture("k8s_cronjobs.json")
        expr = K8S_MAPPINGS["k8s_cronjob"]["jq_expression"]
        entity0 = engine.transform(expr, _inject_cluster(items[0]))[0]
        entity1 = engine.transform(expr, _inject_cluster(items[1]))[0]
        assert entity0["properties"]["active_jobs"] == 0
        assert entity1["properties"]["active_jobs"] == 1


class TestReplicaSetMapping:
    """Tests for replicaset JQ mapping."""

    def test_identifier_format(self, engine):
        items = _load_fixture("k8s_replicasets.json")
        expr = K8S_MAPPINGS["k8s_replicaset"]["jq_expression"]
        entity = engine.transform(expr, _inject_cluster(items[0]))[0]
        assert entity["identifier"] == "k8s-rs-test-cluster-production-backend-api-7d4f8b6c5"

    def test_owner_refs_from_deployment(self, engine):
        items = _load_fixture("k8s_replicasets.json")
        expr = K8S_MAPPINGS["k8s_replicaset"]["jq_expression"]
        entity = engine.transform(expr, _inject_cluster(items[0]))[0]
        assert len(entity["__owner_refs"]) == 1
        assert entity["__owner_refs"][0]["kind"] == "Deployment"

    def test_has_required_keys(self, engine):
        items = _load_fixture("k8s_replicasets.json")
        expr = K8S_MAPPINGS["k8s_replicaset"]["jq_expression"]
        entity = engine.transform(expr, _inject_cluster(items[0]))[0]
        assert entity["owner"] == ["system"]
        assert "identifier" in entity
        assert "title" in entity
        assert "properties" in entity
