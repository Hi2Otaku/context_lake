"""Kubernetes connector syncing namespaces, nodes, deployments, pods, services, and more.

Extends BaseConnector. Uses bearer token authentication via the official
kubernetes Python client (D-04). Produces multi-kind records tagged with
__source_kind for JQ mapping dispatch. Uses asyncio.to_thread to wrap the
synchronous kubernetes client calls.

All 10 K8s resource types are fetched with continue-token pagination (D-01).
Namespace filtering via include/exclude lists (D-06). Inactive ReplicaSets
(spec.replicas == 0) are filtered out (Pitfall 7).
"""

from __future__ import annotations

import asyncio
import logging
import tempfile
from datetime import datetime
from typing import Any
from urllib.parse import urlparse

from context_lake.config import settings
from context_lake.integrations.connector.base import BaseConnector
from context_lake.integrations.encryption import CredentialEncryptor

logger = logging.getLogger(__name__)

# Items per page for K8s API pagination
_PAGE_LIMIT = 100


class KubernetesConnector(BaseConnector):
    """Kubernetes integration connector.

    Syncs namespaces, nodes, deployments, replica sets, pods, services,
    stateful sets, daemon sets, jobs, and cron jobs from a Kubernetes cluster.

    Records are tagged with ``__source_kind`` for multi-blueprint dispatch.
    """

    def __init__(self, config: Any, http_client: Any = None) -> None:
        super().__init__(config, http_client)
        self._core_v1: Any | None = None
        self._apps_v1: Any | None = None
        self._batch_v1: Any | None = None
        self._cluster_name: str = ""
        self._api_client: Any | None = None
        self._ca_cert_file: Any | None = None

    # ------------------------------------------------------------------
    # Authentication (D-04)
    # ------------------------------------------------------------------

    async def authenticate(self) -> None:
        """Authenticate with Kubernetes using a bearer token.

        Decrypts stored credentials, creates a kubernetes client Configuration
        with bearer token auth, and validates connectivity by listing namespaces.
        """
        from kubernetes import client

        encryptor = CredentialEncryptor(settings.fernet_key)
        creds = encryptor.decrypt(self.config.credentials_encrypted)

        token = creds["token"]
        api_server_url = creds["api_server_url"]
        verify_ssl = creds.get("verify_ssl", True)
        ca_cert = creds.get("ca_cert")

        configuration = client.Configuration()
        configuration.host = api_server_url
        configuration.api_key = {"authorization": f"Bearer {token}"}
        configuration.verify_ssl = verify_ssl

        if ca_cert and verify_ssl:
            # Write CA cert to temp file for the SSL context
            self._ca_cert_file = tempfile.NamedTemporaryFile(
                mode="w", suffix=".pem", delete=False
            )
            self._ca_cert_file.write(ca_cert)
            self._ca_cert_file.flush()
            configuration.ssl_ca_cert = self._ca_cert_file.name

        if not verify_ssl:
            configuration.ssl_ca_cert = None
            configuration.assert_hostname = False

        self._api_client = client.ApiClient(configuration)
        self._core_v1 = client.CoreV1Api(self._api_client)
        self._apps_v1 = client.AppsV1Api(self._api_client)
        self._batch_v1 = client.BatchV1Api(self._api_client)

        # Extract cluster name: from config identifier, credentials, or URL hostname
        self._cluster_name = (
            creds.get("cluster_name")
            or getattr(self.config, "identifier", None)
            or urlparse(api_server_url).hostname
            or "unknown"
        )

        # Validate connectivity
        await asyncio.to_thread(self._core_v1.list_namespace, limit=1)

    # ------------------------------------------------------------------
    # Pagination
    # ------------------------------------------------------------------

    async def _list_with_pagination(self, api_call: Any, **kwargs: Any) -> list:
        """Generic paginated K8s API list using continue tokens.

        Fetches ALL pages first (collect items), THEN returns -- no
        interleaved processing (Pitfall 6).
        """
        all_items: list = []
        _continue: str | None = None

        while True:
            call_kwargs = {**kwargs, "limit": _PAGE_LIMIT}
            if _continue:
                call_kwargs["_continue"] = _continue

            response = await asyncio.to_thread(api_call, **call_kwargs)
            all_items.extend(response.items)

            _continue = response.metadata._continue if response.metadata else None
            if not _continue:
                break

        return all_items

    # ------------------------------------------------------------------
    # Serialization
    # ------------------------------------------------------------------

    def _serialize_resource(self, resource: Any, source_kind: str) -> dict:
        """Convert a K8s resource object to a dict with source metadata."""
        data = resource.to_dict()
        data["__source_kind"] = source_kind
        data["__cluster"] = self._cluster_name
        return data

    # ------------------------------------------------------------------
    # Namespace filtering (D-06)
    # ------------------------------------------------------------------

    async def _get_filtered_namespaces(self) -> tuple[list[str], list]:
        """Fetch and filter namespaces based on include/exclude config.

        Returns:
            Tuple of (filtered namespace name strings, raw namespace objects).
        """
        ns_items = await self._list_with_pagination(self._core_v1.list_namespace)
        all_names = [ns.metadata.name for ns in ns_items]

        sync_state = self.config.sync_state or {}
        ns_include = sync_state.get("namespace_include", [])
        ns_exclude = sync_state.get("namespace_exclude", [])

        # Apply include filter
        if ns_include:
            filtered = [n for n in all_names if n in ns_include]
        else:
            filtered = list(all_names)

        # Always apply exclude filter
        if ns_exclude:
            filtered = [n for n in filtered if n not in ns_exclude]

        # Also filter the namespace objects for serialization
        filtered_set = set(filtered)
        filtered_items = [ns for ns in ns_items if ns.metadata.name in filtered_set]

        return filtered, filtered_items

    # ------------------------------------------------------------------
    # Fetching (D-01)
    # ------------------------------------------------------------------

    async def fetch_all(self) -> list[dict[str, Any]]:
        """Fetch all 10 K8s resource types from the cluster.

        Returns records tagged with ``__source_kind`` and ``__cluster``
        for JQ mapping dispatch.
        """
        records: list[dict[str, Any]] = []

        # Get filtered namespaces
        filtered_ns_names, ns_items = await self._get_filtered_namespaces()

        # Cluster-scoped resources
        # Nodes
        try:
            nodes = await self._list_with_pagination(self._core_v1.list_node)
            for node in nodes:
                records.append(self._serialize_resource(node, "k8s_node"))
        except Exception as exc:
            self.record_error({"resource": "nodes"}, f"Failed to fetch nodes: {exc}")

        # Namespaces (serialize from already-fetched objects)
        for ns in ns_items:
            records.append(self._serialize_resource(ns, "k8s_namespace"))

        # Namespaced resources -- per filtered namespace
        for ns_name in filtered_ns_names:
            # Deployments
            try:
                deployments = await self._list_with_pagination(
                    self._apps_v1.list_namespaced_deployment, namespace=ns_name
                )
                for dep in deployments:
                    records.append(self._serialize_resource(dep, "k8s_deployment"))
            except Exception as exc:
                self.record_error(
                    {"resource": "deployments", "namespace": ns_name},
                    f"Failed to fetch deployments: {exc}",
                )

            # ReplicaSets (filter inactive per Pitfall 7)
            try:
                replicasets = await self._list_with_pagination(
                    self._apps_v1.list_namespaced_replica_set, namespace=ns_name
                )
                for rs in replicasets:
                    # Filter out inactive ReplicaSets (spec.replicas == 0)
                    if rs.spec and rs.spec.replicas and rs.spec.replicas > 0:
                        records.append(self._serialize_resource(rs, "k8s_replicaset"))
            except Exception as exc:
                self.record_error(
                    {"resource": "replicasets", "namespace": ns_name},
                    f"Failed to fetch replicasets: {exc}",
                )

            # Pods
            try:
                pods = await self._list_with_pagination(
                    self._core_v1.list_namespaced_pod, namespace=ns_name
                )
                for pod in pods:
                    records.append(self._serialize_resource(pod, "k8s_pod"))
            except Exception as exc:
                self.record_error(
                    {"resource": "pods", "namespace": ns_name},
                    f"Failed to fetch pods: {exc}",
                )

            # Services
            try:
                services = await self._list_with_pagination(
                    self._core_v1.list_namespaced_service, namespace=ns_name
                )
                for svc in services:
                    records.append(self._serialize_resource(svc, "k8s_service"))
            except Exception as exc:
                self.record_error(
                    {"resource": "services", "namespace": ns_name},
                    f"Failed to fetch services: {exc}",
                )

            # StatefulSets
            try:
                statefulsets = await self._list_with_pagination(
                    self._apps_v1.list_namespaced_stateful_set, namespace=ns_name
                )
                for sts in statefulsets:
                    records.append(self._serialize_resource(sts, "k8s_statefulset"))
            except Exception as exc:
                self.record_error(
                    {"resource": "statefulsets", "namespace": ns_name},
                    f"Failed to fetch statefulsets: {exc}",
                )

            # DaemonSets
            try:
                daemonsets = await self._list_with_pagination(
                    self._apps_v1.list_namespaced_daemon_set, namespace=ns_name
                )
                for ds in daemonsets:
                    records.append(self._serialize_resource(ds, "k8s_daemonset"))
            except Exception as exc:
                self.record_error(
                    {"resource": "daemonsets", "namespace": ns_name},
                    f"Failed to fetch daemonsets: {exc}",
                )

            # Jobs
            try:
                jobs = await self._list_with_pagination(
                    self._batch_v1.list_namespaced_job, namespace=ns_name
                )
                for job in jobs:
                    records.append(self._serialize_resource(job, "k8s_job"))
            except Exception as exc:
                self.record_error(
                    {"resource": "jobs", "namespace": ns_name},
                    f"Failed to fetch jobs: {exc}",
                )

            # CronJobs
            try:
                cronjobs = await self._list_with_pagination(
                    self._batch_v1.list_namespaced_cron_job, namespace=ns_name
                )
                for cj in cronjobs:
                    records.append(self._serialize_resource(cj, "k8s_cronjob"))
            except Exception as exc:
                self.record_error(
                    {"resource": "cronjobs", "namespace": ns_name},
                    f"Failed to fetch cronjobs: {exc}",
                )

        return records

    # ------------------------------------------------------------------
    # Incremental sync (D-07)
    # ------------------------------------------------------------------

    async def fetch_changes(self, since: datetime) -> list[dict[str, Any]]:
        """Fetch changed records since the given timestamp.

        K8s API has no modified_since filter, so this delegates to fetch_all().
        The upsert is idempotent -- unchanged entities just get updated_at refreshed.
        """
        return await self.fetch_all()

    # ------------------------------------------------------------------
    # Connector identity
    # ------------------------------------------------------------------

    def get_kind(self) -> str:
        """Return 'kubernetes' as the connector kind identifier."""
        return "kubernetes"

    # ------------------------------------------------------------------
    # Stale detection (D-08)
    # ------------------------------------------------------------------

    def get_stale_entity_identifiers(
        self, synced_identifiers: set[str], all_known_identifiers: set[str]
    ) -> set[str]:
        """Return identifiers of entities that were NOT synced in this run.

        Args:
            synced_identifiers: Set of identifiers that were just synced.
            all_known_identifiers: Set of all previously known identifiers.

        Returns:
            Set of identifiers NOT in synced_identifiers (stale entities).
        """
        return all_known_identifiers - synced_identifiers
