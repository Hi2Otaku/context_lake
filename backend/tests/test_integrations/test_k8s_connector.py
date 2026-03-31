"""Tests for KubernetesConnector with mocked K8s client."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from context_lake.integrations.connector.kubernetes import KubernetesConnector

FIXTURES = Path(__file__).parent / "fixtures"


def _load_fixture(name: str):
    return json.loads((FIXTURES / name).read_text())


class _MockK8sResource:
    """Mock K8s resource object with to_dict() method."""

    def __init__(self, data: dict):
        self._data = data
        # Build attribute access for common fields
        self.metadata = SimpleNamespace(
            name=data.get("metadata", {}).get("name", ""),
            namespace=data.get("metadata", {}).get("namespace"),
            uid=data.get("metadata", {}).get("uid", ""),
            _continue=None,
            owner_references=data.get("metadata", {}).get("owner_references", []),
        )
        self.spec = SimpleNamespace(
            replicas=data.get("spec", {}).get("replicas"),
            containers=data.get("spec", {}).get("containers", []),
            node_name=data.get("spec", {}).get("node_name"),
        )
        self.status = SimpleNamespace(
            phase=data.get("status", {}).get("phase"),
            conditions=data.get("status", {}).get("conditions", []),
            container_statuses=data.get("status", {}).get("container_statuses", []),
        )

    def to_dict(self):
        return dict(self._data)


class _MockK8sListResponse:
    """Mock K8s API list response with items and metadata._continue."""

    def __init__(self, items: list[_MockK8sResource], continue_token: str | None = None):
        self.items = items
        self.metadata = SimpleNamespace(_continue=continue_token)


def _make_config(
    sync_state=None,
    credentials_encrypted="fake-encrypted",
    identifier="test-cluster",
):
    """Create a mock IntegrationConfig."""
    return SimpleNamespace(
        credentials_encrypted=credentials_encrypted,
        sync_state=sync_state or {},
        identifier=identifier,
    )


def _make_list_response(fixture_data: list[dict], continue_token: str | None = None):
    """Build a mock K8s list response from fixture data."""
    items = [_MockK8sResource(d) for d in fixture_data]
    return _MockK8sListResponse(items, continue_token)


def _build_patched_connector(config=None, creds=None):
    """Build a KubernetesConnector with kubernetes.client fully mocked."""
    if config is None:
        config = _make_config()
    if creds is None:
        creds = {"token": "test-token", "api_server_url": "https://k8s.test:6443"}

    connector = KubernetesConnector(config=config)
    return connector, creds


@pytest.fixture
def ns_fixture():
    return _load_fixture("k8s_namespaces.json")


@pytest.fixture
def node_fixture():
    return _load_fixture("k8s_nodes.json")


@pytest.fixture
def pod_fixture():
    return _load_fixture("k8s_pods.json")


@pytest.fixture
def deploy_fixture():
    return _load_fixture("k8s_deployments.json")


@pytest.fixture
def rs_fixture():
    return _load_fixture("k8s_replicasets.json")


@pytest.fixture
def svc_fixture():
    return _load_fixture("k8s_services.json")


@pytest.fixture
def sts_fixture():
    return _load_fixture("k8s_statefulsets.json")


@pytest.fixture
def ds_fixture():
    return _load_fixture("k8s_daemonsets.json")


@pytest.fixture
def job_fixture():
    return _load_fixture("k8s_jobs.json")


@pytest.fixture
def cj_fixture():
    return _load_fixture("k8s_cronjobs.json")


# Patch targets
_K8S_CLIENT = "context_lake.integrations.connector.kubernetes"


@pytest.mark.asyncio
async def test_authenticate():
    """Verify authenticate sets up Configuration with bearer token and validates connectivity."""
    connector, creds = _build_patched_connector()

    mock_configuration = MagicMock()
    mock_api_client = MagicMock()
    mock_core_v1 = MagicMock()
    mock_apps_v1 = MagicMock()
    mock_batch_v1 = MagicMock()

    # list_namespace for validation
    mock_core_v1.list_namespace.return_value = _MockK8sListResponse([])

    with (
        patch(f"{_K8S_CLIENT}.CredentialEncryptor") as mock_encryptor_cls,
        patch("kubernetes.client.Configuration", return_value=mock_configuration),
        patch("kubernetes.client.ApiClient", return_value=mock_api_client),
        patch("kubernetes.client.CoreV1Api", return_value=mock_core_v1),
        patch("kubernetes.client.AppsV1Api", return_value=mock_apps_v1),
        patch("kubernetes.client.BatchV1Api", return_value=mock_batch_v1),
    ):
        mock_encryptor_cls.return_value.decrypt.return_value = creds

        await connector.authenticate()

        # Verify configuration
        assert mock_configuration.host == "https://k8s.test:6443"
        assert mock_configuration.api_key == {"authorization": "Bearer test-token"}

        # Verify connectivity check
        mock_core_v1.list_namespace.assert_called_once_with(limit=1)

        # Verify cluster name extraction
        assert connector._cluster_name == "test-cluster"


@pytest.mark.asyncio
async def test_authenticate_failure():
    """Verify auth failure propagates when connectivity check fails."""
    connector, creds = _build_patched_connector()

    mock_configuration = MagicMock()
    mock_api_client = MagicMock()
    mock_core_v1 = MagicMock()
    mock_core_v1.list_namespace.side_effect = Exception("Connection refused")

    with (
        patch(f"{_K8S_CLIENT}.CredentialEncryptor") as mock_encryptor_cls,
        patch("kubernetes.client.Configuration", return_value=mock_configuration),
        patch("kubernetes.client.ApiClient", return_value=mock_api_client),
        patch("kubernetes.client.CoreV1Api", return_value=mock_core_v1),
        patch("kubernetes.client.AppsV1Api"),
        patch("kubernetes.client.BatchV1Api"),
    ):
        mock_encryptor_cls.return_value.decrypt.return_value = creds

        with pytest.raises(Exception, match="Connection refused"):
            await connector.authenticate()


@pytest.mark.asyncio
async def test_fetch_all(
    ns_fixture, node_fixture, pod_fixture, deploy_fixture,
    rs_fixture, svc_fixture, sts_fixture, ds_fixture, job_fixture, cj_fixture,
):
    """Verify fetch_all returns all 10 resource types with __source_kind and __cluster."""
    config = _make_config(sync_state={})
    connector = KubernetesConnector(config=config)

    # Set up internal state as if authenticate() ran
    connector._cluster_name = "test-cluster"

    ns_names = [ns["metadata"]["name"] for ns in ns_fixture]
    ns_items = [_MockK8sResource(ns) for ns in ns_fixture]

    # Mock all API calls
    connector._core_v1 = MagicMock()
    connector._apps_v1 = MagicMock()
    connector._batch_v1 = MagicMock()

    # Namespace list (used for filtering + serialization)
    connector._core_v1.list_namespace.return_value = _MockK8sListResponse(ns_items)
    # Node list
    connector._core_v1.list_node.return_value = _make_list_response(node_fixture)
    # Namespaced resources per namespace
    connector._core_v1.list_namespaced_pod.return_value = _make_list_response(pod_fixture)
    connector._core_v1.list_namespaced_service.return_value = _make_list_response(svc_fixture)
    connector._apps_v1.list_namespaced_deployment.return_value = _make_list_response(deploy_fixture)
    connector._apps_v1.list_namespaced_replica_set.return_value = _make_list_response(rs_fixture)
    connector._apps_v1.list_namespaced_stateful_set.return_value = _make_list_response(sts_fixture)
    connector._apps_v1.list_namespaced_daemon_set.return_value = _make_list_response(ds_fixture)
    connector._batch_v1.list_namespaced_job.return_value = _make_list_response(job_fixture)
    connector._batch_v1.list_namespaced_cron_job.return_value = _make_list_response(cj_fixture)

    records = await connector.fetch_all()

    # Verify all records have __source_kind and __cluster
    for record in records:
        assert "__source_kind" in record, f"Missing __source_kind in {record.get('metadata', {}).get('name', 'unknown')}"
        assert "__cluster" in record
        assert record["__cluster"] == "test-cluster"

    # Verify all 10 source kinds present
    source_kinds = {r["__source_kind"] for r in records}
    expected_kinds = {
        "k8s_namespace", "k8s_node", "k8s_deployment", "k8s_pod",
        "k8s_service", "k8s_statefulset", "k8s_daemonset",
        "k8s_job", "k8s_cronjob", "k8s_replicaset",
    }
    assert expected_kinds == source_kinds, f"Missing kinds: {expected_kinds - source_kinds}"

    # Verify record count: nodes + namespaces + (per-namespace resources * num namespaces)
    num_ns = len(ns_fixture)
    expected_count = (
        len(node_fixture)
        + len(ns_fixture)
        + (len(deploy_fixture) + len(rs_fixture) + len(pod_fixture)
           + len(svc_fixture) + len(sts_fixture) + len(ds_fixture)
           + len(job_fixture) + len(cj_fixture)) * num_ns
    )
    assert len(records) == expected_count


@pytest.mark.asyncio
async def test_namespace_filtering_include():
    """Verify namespace_include filters to only specified namespaces."""
    config = _make_config(sync_state={"namespace_include": ["default"]})
    connector = KubernetesConnector(config=config)
    connector._cluster_name = "test-cluster"

    ns_data = _load_fixture("k8s_namespaces.json")
    ns_items = [_MockK8sResource(ns) for ns in ns_data]

    connector._core_v1 = MagicMock()
    connector._apps_v1 = MagicMock()
    connector._batch_v1 = MagicMock()

    connector._core_v1.list_namespace.return_value = _MockK8sListResponse(ns_items)
    connector._core_v1.list_node.return_value = _MockK8sListResponse([])

    # Per-namespace calls -- return empty for simplicity
    empty_response = _MockK8sListResponse([])
    connector._core_v1.list_namespaced_pod.return_value = empty_response
    connector._core_v1.list_namespaced_service.return_value = empty_response
    connector._apps_v1.list_namespaced_deployment.return_value = empty_response
    connector._apps_v1.list_namespaced_replica_set.return_value = empty_response
    connector._apps_v1.list_namespaced_stateful_set.return_value = empty_response
    connector._apps_v1.list_namespaced_daemon_set.return_value = empty_response
    connector._batch_v1.list_namespaced_job.return_value = empty_response
    connector._batch_v1.list_namespaced_cron_job.return_value = empty_response

    records = await connector.fetch_all()

    # Only "default" namespace should be serialized
    ns_records = [r for r in records if r["__source_kind"] == "k8s_namespace"]
    assert len(ns_records) == 1
    assert ns_records[0]["metadata"]["name"] == "default"

    # Namespaced resources should only be fetched for "default"
    connector._core_v1.list_namespaced_pod.assert_called_once()
    call_kwargs = connector._core_v1.list_namespaced_pod.call_args
    assert call_kwargs.kwargs.get("namespace") == "default" or call_kwargs[1].get("namespace") == "default"


@pytest.mark.asyncio
async def test_namespace_filtering_exclude():
    """Verify namespace_exclude removes specified namespaces."""
    ns_data = [
        {"metadata": {"name": "default", "uid": "ns1"}, "status": {"phase": "Active"}},
        {"metadata": {"name": "kube-system", "uid": "ns2"}, "status": {"phase": "Active"}},
        {"metadata": {"name": "production", "uid": "ns3"}, "status": {"phase": "Active"}},
    ]
    config = _make_config(sync_state={"namespace_exclude": ["kube-system"]})
    connector = KubernetesConnector(config=config)
    connector._cluster_name = "test-cluster"

    connector._core_v1 = MagicMock()
    connector._apps_v1 = MagicMock()
    connector._batch_v1 = MagicMock()

    connector._core_v1.list_namespace.return_value = _MockK8sListResponse(
        [_MockK8sResource(ns) for ns in ns_data]
    )
    connector._core_v1.list_node.return_value = _MockK8sListResponse([])

    empty_response = _MockK8sListResponse([])
    connector._core_v1.list_namespaced_pod.return_value = empty_response
    connector._core_v1.list_namespaced_service.return_value = empty_response
    connector._apps_v1.list_namespaced_deployment.return_value = empty_response
    connector._apps_v1.list_namespaced_replica_set.return_value = empty_response
    connector._apps_v1.list_namespaced_stateful_set.return_value = empty_response
    connector._apps_v1.list_namespaced_daemon_set.return_value = empty_response
    connector._batch_v1.list_namespaced_job.return_value = empty_response
    connector._batch_v1.list_namespaced_cron_job.return_value = empty_response

    records = await connector.fetch_all()

    ns_records = [r for r in records if r["__source_kind"] == "k8s_namespace"]
    ns_names = {r["metadata"]["name"] for r in ns_records}
    assert "kube-system" not in ns_names
    assert "default" in ns_names
    assert "production" in ns_names


@pytest.mark.asyncio
async def test_namespace_filtering_both():
    """Verify include + exclude: include wins, exclude applied after."""
    ns_data = [
        {"metadata": {"name": "default", "uid": "ns1"}, "status": {"phase": "Active"}},
        {"metadata": {"name": "kube-system", "uid": "ns2"}, "status": {"phase": "Active"}},
        {"metadata": {"name": "production", "uid": "ns3"}, "status": {"phase": "Active"}},
    ]
    config = _make_config(sync_state={
        "namespace_include": ["default", "kube-system"],
        "namespace_exclude": ["kube-system"],
    })
    connector = KubernetesConnector(config=config)
    connector._cluster_name = "test-cluster"

    connector._core_v1 = MagicMock()
    connector._apps_v1 = MagicMock()
    connector._batch_v1 = MagicMock()

    connector._core_v1.list_namespace.return_value = _MockK8sListResponse(
        [_MockK8sResource(ns) for ns in ns_data]
    )
    connector._core_v1.list_node.return_value = _MockK8sListResponse([])

    empty_response = _MockK8sListResponse([])
    connector._core_v1.list_namespaced_pod.return_value = empty_response
    connector._core_v1.list_namespaced_service.return_value = empty_response
    connector._apps_v1.list_namespaced_deployment.return_value = empty_response
    connector._apps_v1.list_namespaced_replica_set.return_value = empty_response
    connector._apps_v1.list_namespaced_stateful_set.return_value = empty_response
    connector._apps_v1.list_namespaced_daemon_set.return_value = empty_response
    connector._batch_v1.list_namespaced_job.return_value = empty_response
    connector._batch_v1.list_namespaced_cron_job.return_value = empty_response

    records = await connector.fetch_all()

    ns_records = [r for r in records if r["__source_kind"] == "k8s_namespace"]
    ns_names = {r["metadata"]["name"] for r in ns_records}
    # Include has default+kube-system, but exclude removes kube-system
    assert ns_names == {"default"}


@pytest.mark.asyncio
async def test_owner_references(pod_fixture):
    """Verify serialized records preserve owner_references for JQ mapping."""
    config = _make_config()
    connector = KubernetesConnector(config=config)
    connector._cluster_name = "test-cluster"

    connector._core_v1 = MagicMock()
    connector._apps_v1 = MagicMock()
    connector._batch_v1 = MagicMock()

    # Single namespace
    ns_data = [{"metadata": {"name": "production", "uid": "ns1"}, "status": {"phase": "Active"}}]
    connector._core_v1.list_namespace.return_value = _MockK8sListResponse(
        [_MockK8sResource(ns) for ns in ns_data]
    )
    connector._core_v1.list_node.return_value = _MockK8sListResponse([])
    connector._core_v1.list_namespaced_pod.return_value = _make_list_response(pod_fixture)

    empty_response = _MockK8sListResponse([])
    connector._core_v1.list_namespaced_service.return_value = empty_response
    connector._apps_v1.list_namespaced_deployment.return_value = empty_response
    connector._apps_v1.list_namespaced_replica_set.return_value = empty_response
    connector._apps_v1.list_namespaced_stateful_set.return_value = empty_response
    connector._apps_v1.list_namespaced_daemon_set.return_value = empty_response
    connector._batch_v1.list_namespaced_job.return_value = empty_response
    connector._batch_v1.list_namespaced_cron_job.return_value = empty_response

    records = await connector.fetch_all()

    pod_records = [r for r in records if r["__source_kind"] == "k8s_pod"]
    assert len(pod_records) == 2

    # First pod has owner_references
    pod = pod_records[0]
    assert "metadata" in pod
    assert "owner_references" in pod["metadata"]
    owner_refs = pod["metadata"]["owner_references"]
    assert len(owner_refs) == 1
    assert owner_refs[0]["kind"] == "ReplicaSet"
    assert pod["__source_kind"] == "k8s_pod"


@pytest.mark.asyncio
async def test_health_status(pod_fixture, deploy_fixture, node_fixture):
    """Verify health status fields are preserved in serialized output."""
    config = _make_config()
    connector = KubernetesConnector(config=config)
    connector._cluster_name = "test-cluster"

    connector._core_v1 = MagicMock()
    connector._apps_v1 = MagicMock()
    connector._batch_v1 = MagicMock()

    ns_data = [{"metadata": {"name": "production", "uid": "ns1"}, "status": {"phase": "Active"}}]
    connector._core_v1.list_namespace.return_value = _MockK8sListResponse(
        [_MockK8sResource(ns) for ns in ns_data]
    )
    connector._core_v1.list_node.return_value = _make_list_response(node_fixture)
    connector._core_v1.list_namespaced_pod.return_value = _make_list_response(pod_fixture)
    connector._apps_v1.list_namespaced_deployment.return_value = _make_list_response(deploy_fixture)

    empty_response = _MockK8sListResponse([])
    connector._core_v1.list_namespaced_service.return_value = empty_response
    connector._apps_v1.list_namespaced_replica_set.return_value = empty_response
    connector._apps_v1.list_namespaced_stateful_set.return_value = empty_response
    connector._apps_v1.list_namespaced_daemon_set.return_value = empty_response
    connector._batch_v1.list_namespaced_job.return_value = empty_response
    connector._batch_v1.list_namespaced_cron_job.return_value = empty_response

    records = await connector.fetch_all()

    # Pods have status.phase
    pods = [r for r in records if r["__source_kind"] == "k8s_pod"]
    assert pods[0]["status"]["phase"] == "Running"

    # Deployments have status.conditions
    deploys = [r for r in records if r["__source_kind"] == "k8s_deployment"]
    assert len(deploys[0]["status"]["conditions"]) > 0

    # Nodes have status.conditions
    nodes = [r for r in records if r["__source_kind"] == "k8s_node"]
    assert len(nodes[0]["status"]["conditions"]) > 0
    assert nodes[0]["status"]["conditions"][0]["type"] == "Ready"


@pytest.mark.asyncio
async def test_stale_cleanup():
    """Verify get_stale_entity_identifiers detects entities not synced."""
    connector = KubernetesConnector(config=_make_config())

    synced = {"pod-a", "pod-b", "pod-c"}
    all_known = {"pod-a", "pod-b", "pod-c", "pod-old", "pod-removed"}

    stale = connector.get_stale_entity_identifiers(synced, all_known)
    assert stale == {"pod-old", "pod-removed"}


@pytest.mark.asyncio
async def test_pagination():
    """Verify pagination collects items from all pages using continue tokens."""
    config = _make_config()
    connector = KubernetesConnector(config=config)
    connector._cluster_name = "test-cluster"

    # Create two pages of namespace data
    page1_data = [{"metadata": {"name": "ns1", "uid": "uid1"}, "status": {"phase": "Active"}}]
    page2_data = [{"metadata": {"name": "ns2", "uid": "uid2"}, "status": {"phase": "Active"}}]

    page1 = _MockK8sListResponse(
        [_MockK8sResource(d) for d in page1_data],
        continue_token="page2token",
    )
    page2 = _MockK8sListResponse(
        [_MockK8sResource(d) for d in page2_data],
        continue_token=None,
    )

    mock_api_call = MagicMock(side_effect=[page1, page2])

    items = await connector._list_with_pagination(mock_api_call)

    assert len(items) == 2
    assert items[0].metadata.name == "ns1"
    assert items[1].metadata.name == "ns2"

    # Verify second call included _continue parameter
    assert mock_api_call.call_count == 2
    second_call_kwargs = mock_api_call.call_args_list[1][1]
    assert second_call_kwargs["_continue"] == "page2token"


@pytest.mark.asyncio
async def test_fetch_changes_delegates_to_fetch_all():
    """Verify fetch_changes delegates to fetch_all (D-07)."""
    config = _make_config()
    connector = KubernetesConnector(config=config)
    connector._cluster_name = "test-cluster"

    # Mock fetch_all to return test data
    test_records = [{"__source_kind": "k8s_pod", "name": "test"}]
    connector.fetch_all = AsyncMock(return_value=test_records)

    result = await connector.fetch_changes(since=datetime(2025, 1, 1, tzinfo=timezone.utc))

    assert result == test_records
    connector.fetch_all.assert_called_once()


def test_get_kind():
    """Verify get_kind returns 'kubernetes'."""
    connector = KubernetesConnector(config=_make_config())
    assert connector.get_kind() == "kubernetes"


@pytest.mark.asyncio
async def test_partial_failure_tolerance():
    """Verify that failure in one namespace doesn't block others."""
    config = _make_config()
    connector = KubernetesConnector(config=config)
    connector._cluster_name = "test-cluster"

    connector._core_v1 = MagicMock()
    connector._apps_v1 = MagicMock()
    connector._batch_v1 = MagicMock()

    ns_data = [
        {"metadata": {"name": "ns1", "uid": "uid1"}, "status": {"phase": "Active"}},
        {"metadata": {"name": "ns2", "uid": "uid2"}, "status": {"phase": "Active"}},
    ]
    connector._core_v1.list_namespace.return_value = _MockK8sListResponse(
        [_MockK8sResource(ns) for ns in ns_data]
    )
    connector._core_v1.list_node.return_value = _MockK8sListResponse([])

    # Deployment fetch fails for ns1 but succeeds for ns2
    call_count = [0]

    def deployment_side_effect(**kwargs):
        call_count[0] += 1
        ns = kwargs.get("namespace", "")
        if ns == "ns1":
            raise Exception("API timeout for ns1")
        return _MockK8sListResponse([])

    connector._apps_v1.list_namespaced_deployment.side_effect = deployment_side_effect

    empty_response = _MockK8sListResponse([])
    connector._core_v1.list_namespaced_pod.return_value = empty_response
    connector._core_v1.list_namespaced_service.return_value = empty_response
    connector._apps_v1.list_namespaced_replica_set.return_value = empty_response
    connector._apps_v1.list_namespaced_stateful_set.return_value = empty_response
    connector._apps_v1.list_namespaced_daemon_set.return_value = empty_response
    connector._batch_v1.list_namespaced_job.return_value = empty_response
    connector._batch_v1.list_namespaced_cron_job.return_value = empty_response

    records = await connector.fetch_all()

    # Should still have namespace records (not blocked by deployment failure)
    ns_records = [r for r in records if r["__source_kind"] == "k8s_namespace"]
    assert len(ns_records) == 2

    # Error should be recorded
    assert len(connector.errors) >= 1
    assert "API timeout" in connector.errors[0]["error"]


@pytest.mark.asyncio
async def test_replicaset_filtering(rs_fixture):
    """Verify inactive ReplicaSets (replicas==0) are excluded (Pitfall 7)."""
    config = _make_config()
    connector = KubernetesConnector(config=config)
    connector._cluster_name = "test-cluster"

    connector._core_v1 = MagicMock()
    connector._apps_v1 = MagicMock()
    connector._batch_v1 = MagicMock()

    ns_data = [{"metadata": {"name": "production", "uid": "ns1"}, "status": {"phase": "Active"}}]
    connector._core_v1.list_namespace.return_value = _MockK8sListResponse(
        [_MockK8sResource(ns) for ns in ns_data]
    )
    connector._core_v1.list_node.return_value = _MockK8sListResponse([])

    # Add an inactive ReplicaSet (replicas=0)
    inactive_rs = {
        "metadata": {"name": "old-rs", "namespace": "production", "uid": "rs-uid-old"},
        "spec": {"replicas": 0},
        "status": {"replicas": 0, "ready_replicas": 0},
    }
    all_rs = rs_fixture + [inactive_rs]

    connector._apps_v1.list_namespaced_replica_set.return_value = _make_list_response(all_rs)

    empty_response = _MockK8sListResponse([])
    connector._core_v1.list_namespaced_pod.return_value = empty_response
    connector._core_v1.list_namespaced_service.return_value = empty_response
    connector._apps_v1.list_namespaced_deployment.return_value = empty_response
    connector._apps_v1.list_namespaced_stateful_set.return_value = empty_response
    connector._apps_v1.list_namespaced_daemon_set.return_value = empty_response
    connector._batch_v1.list_namespaced_job.return_value = empty_response
    connector._batch_v1.list_namespaced_cron_job.return_value = empty_response

    records = await connector.fetch_all()

    rs_records = [r for r in records if r["__source_kind"] == "k8s_replicaset"]
    # Only active ReplicaSets (replicas > 0) should be included
    assert len(rs_records) == len(rs_fixture)  # inactive one excluded
    for r in rs_records:
        assert r["spec"]["replicas"] > 0


@pytest.mark.asyncio
async def test_verify_ssl_false():
    """Verify verify_ssl=False disables SSL verification and hostname assertion."""
    creds = {
        "token": "test-token",
        "api_server_url": "https://k8s.test:6443",
        "verify_ssl": False,
    }
    connector, _ = _build_patched_connector(creds=creds)

    mock_configuration = MagicMock()
    mock_api_client = MagicMock()
    mock_core_v1 = MagicMock()
    mock_core_v1.list_namespace.return_value = _MockK8sListResponse([])

    with (
        patch(f"{_K8S_CLIENT}.CredentialEncryptor") as mock_encryptor_cls,
        patch("kubernetes.client.Configuration", return_value=mock_configuration),
        patch("kubernetes.client.ApiClient", return_value=mock_api_client),
        patch("kubernetes.client.CoreV1Api", return_value=mock_core_v1),
        patch("kubernetes.client.AppsV1Api"),
        patch("kubernetes.client.BatchV1Api"),
    ):
        mock_encryptor_cls.return_value.decrypt.return_value = creds

        await connector.authenticate()

        assert mock_configuration.verify_ssl is False
        assert mock_configuration.assert_hostname is False
