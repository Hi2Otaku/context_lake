"""Tests for Kubernetes blueprint definitions."""

from __future__ import annotations

import pytest

from context_lake.integrations.blueprints import ALL_BLUEPRINTS
from context_lake.integrations.blueprints.k8s_cronjob import K8S_CRONJOB_BLUEPRINT
from context_lake.integrations.blueprints.k8s_daemonset import K8S_DAEMONSET_BLUEPRINT
from context_lake.integrations.blueprints.k8s_deployment import K8S_DEPLOYMENT_BLUEPRINT
from context_lake.integrations.blueprints.k8s_job import K8S_JOB_BLUEPRINT
from context_lake.integrations.blueprints.k8s_namespace import K8S_NAMESPACE_BLUEPRINT
from context_lake.integrations.blueprints.k8s_node import K8S_NODE_BLUEPRINT
from context_lake.integrations.blueprints.k8s_pod import K8S_POD_BLUEPRINT
from context_lake.integrations.blueprints.k8s_replicaset import K8S_REPLICASET_BLUEPRINT
from context_lake.integrations.blueprints.k8s_service import K8S_SERVICE_BLUEPRINT
from context_lake.integrations.blueprints.k8s_statefulset import K8S_STATEFULSET_BLUEPRINT

K8S_BLUEPRINTS = [
    K8S_NAMESPACE_BLUEPRINT,
    K8S_NODE_BLUEPRINT,
    K8S_DEPLOYMENT_BLUEPRINT,
    K8S_REPLICASET_BLUEPRINT,
    K8S_POD_BLUEPRINT,
    K8S_SERVICE_BLUEPRINT,
    K8S_STATEFULSET_BLUEPRINT,
    K8S_DAEMONSET_BLUEPRINT,
    K8S_JOB_BLUEPRINT,
    K8S_CRONJOB_BLUEPRINT,
]

K8S_IDENTIFIERS = {
    "k8s-namespace",
    "k8s-node",
    "k8s-deployment",
    "k8s-replicaset",
    "k8s-pod",
    "k8s-service",
    "k8s-statefulset",
    "k8s-daemonset",
    "k8s-job",
    "k8s-cronjob",
}


class TestAllBlueprintsContainsK8s:
    """Tests that ALL_BLUEPRINTS includes all 10 K8s blueprints."""

    def test_all_blueprints_contains_all_10_k8s(self):
        ids = {bp["identifier"] for bp in ALL_BLUEPRINTS}
        assert K8S_IDENTIFIERS.issubset(ids), f"Missing: {K8S_IDENTIFIERS - ids}"

    def test_all_blueprints_has_17_total(self):
        # 7 git + 10 k8s
        assert len(ALL_BLUEPRINTS) == 17


class TestK8sBlueprintStructure:
    """Tests that each K8s blueprint has required fields."""

    @pytest.mark.parametrize("bp", K8S_BLUEPRINTS, ids=[b["identifier"] for b in K8S_BLUEPRINTS])
    def test_has_required_keys(self, bp):
        assert "identifier" in bp
        assert "title" in bp
        assert "schema" in bp
        assert "properties" in bp["schema"]

    @pytest.mark.parametrize("bp", K8S_BLUEPRINTS, ids=[b["identifier"] for b in K8S_BLUEPRINTS])
    def test_has_description(self, bp):
        assert "description" in bp
        assert len(bp["description"]) > 0


class TestK8sPodBlueprint:
    """Tests for k8s-pod blueprint specifics."""

    def test_has_phase_property(self):
        props = K8S_POD_BLUEPRINT["schema"]["properties"]
        assert "phase" in props

    def test_phase_enum_values(self):
        phase = K8S_POD_BLUEPRINT["schema"]["properties"]["phase"]
        assert phase["enum"] == ["Running", "Pending", "Failed", "Succeeded", "Unknown"]

    def test_has_node_name_property(self):
        props = K8S_POD_BLUEPRINT["schema"]["properties"]
        assert "node_name" in props

    def test_has_restart_count(self):
        props = K8S_POD_BLUEPRINT["schema"]["properties"]
        assert "restart_count" in props


class TestK8sDeploymentBlueprint:
    """Tests for k8s-deployment blueprint specifics."""

    def test_has_conditions_property(self):
        props = K8S_DEPLOYMENT_BLUEPRINT["schema"]["properties"]
        assert "conditions" in props

    def test_has_strategy_enum(self):
        strategy = K8S_DEPLOYMENT_BLUEPRINT["schema"]["properties"]["strategy"]
        assert strategy["enum"] == ["RollingUpdate", "Recreate"]


class TestK8sNodeBlueprint:
    """Tests for k8s-node blueprint specifics."""

    def test_has_conditions_property(self):
        props = K8S_NODE_BLUEPRINT["schema"]["properties"]
        assert "conditions" in props

    def test_has_capacity_fields(self):
        props = K8S_NODE_BLUEPRINT["schema"]["properties"]
        assert "capacity_cpu" in props
        assert "capacity_memory" in props
        assert "allocatable_cpu" in props
        assert "allocatable_memory" in props


class TestK8sRelationTargets:
    """Tests that relation targets reference valid blueprint identifiers."""

    def test_all_relation_targets_exist_in_all_blueprints(self):
        all_ids = {bp["identifier"] for bp in ALL_BLUEPRINTS}
        for bp in K8S_BLUEPRINTS:
            relations = bp.get("relations", {})
            for rel_name, rel_config in relations.items():
                target = rel_config["target"]
                assert target in all_ids, (
                    f"Blueprint {bp['identifier']} relation '{rel_name}' "
                    f"targets '{target}' which is not in ALL_BLUEPRINTS"
                )

    def test_pod_has_three_relations(self):
        relations = K8S_POD_BLUEPRINT["relations"]
        assert "namespace" in relations
        assert "replicaset" in relations
        assert "node" in relations

    def test_replicaset_has_deployment_relation(self):
        relations = K8S_REPLICASET_BLUEPRINT["relations"]
        assert "deployment" in relations
        assert relations["deployment"]["target"] == "k8s-deployment"

    def test_namespace_has_no_relations(self):
        assert K8S_NAMESPACE_BLUEPRINT["relations"] == {}

    def test_node_has_no_relations(self):
        assert K8S_NODE_BLUEPRINT["relations"] == {}
