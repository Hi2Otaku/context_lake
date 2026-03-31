"""Default JQ mapping expressions for the Kubernetes connector.

Each entry maps a source_kind to a JQ expression and target blueprint.
The connector tags every raw record with __source_kind and __cluster
before passing to execute_sync.

Input data uses snake_case field names from the K8s Python client to_dict().
"""

K8S_MAPPINGS: dict[str, dict[str, str]] = {
    "k8s_namespace": {
        "target_blueprint_id": "k8s-namespace",
        "jq_expression": (
            "{"
            '  identifier: ("k8s-ns-" + .__cluster + "-" + .metadata.name),'
            "  title: .metadata.name,"
            '  owner: ["system"],'
            "  properties: {"
            "    name: .metadata.name,"
            "    cluster: .__cluster,"
            "    labels: (.metadata.labels // {}),"
            "    annotations: (.metadata.annotations // {}),"
            "    status_phase: .status.phase,"
            "    created_at: .metadata.creation_timestamp"
            "  }"
            "}"
        ),
    },
    "k8s_node": {
        "target_blueprint_id": "k8s-node",
        "jq_expression": (
            "{"
            '  identifier: ("k8s-node-" + .__cluster + "-" + .metadata.name),'
            "  title: .metadata.name,"
            '  owner: ["system"],'
            "  properties: {"
            "    name: .metadata.name,"
            "    cluster: .__cluster,"
            "    labels: (.metadata.labels // {}),"
            "    conditions: (.status.conditions // []),"
            "    capacity_cpu: (.status.capacity.cpu // null),"
            "    capacity_memory: (.status.capacity.memory // null),"
            "    allocatable_cpu: (.status.allocatable.cpu // null),"
            "    allocatable_memory: (.status.allocatable.memory // null),"
            "    os_image: (.status.node_info.os_image // null),"
            "    kernel_version: (.status.node_info.kernel_version // null),"
            "    container_runtime: (.status.node_info.container_runtime_version // null),"
            "    kubelet_version: (.status.node_info.kubelet_version // null),"
            "    created_at: .metadata.creation_timestamp"
            "  }"
            "}"
        ),
    },
    "k8s_deployment": {
        "target_blueprint_id": "k8s-deployment",
        "jq_expression": (
            "{"
            '  identifier: ("k8s-deploy-" + .__cluster + "-" + .metadata.namespace + "-" + .metadata.name),'
            "  title: .metadata.name,"
            '  owner: ["system"],'
            "  properties: {"
            "    namespace: .metadata.namespace,"
            "    cluster: .__cluster,"
            "    replicas_desired: (.spec.replicas // 0),"
            "    replicas_ready: (.status.ready_replicas // 0),"
            "    replicas_available: (.status.available_replicas // 0),"
            "    strategy: (.spec.strategy.type // null),"
            "    conditions: (.status.conditions // []),"
            "    labels: (.metadata.labels // {}),"
            "    created_at: .metadata.creation_timestamp"
            "  },"
            "  __owner_refs: [.metadata.owner_references[]? | {kind: .kind, name: .name, uid: .uid}]"
            "}"
        ),
    },
    "k8s_replicaset": {
        "target_blueprint_id": "k8s-replicaset",
        "jq_expression": (
            "{"
            '  identifier: ("k8s-rs-" + .__cluster + "-" + .metadata.namespace + "-" + .metadata.name),'
            "  title: .metadata.name,"
            '  owner: ["system"],'
            "  properties: {"
            "    namespace: .metadata.namespace,"
            "    cluster: .__cluster,"
            "    replicas_desired: (.spec.replicas // 0),"
            "    replicas_ready: (.status.ready_replicas // 0),"
            "    labels: (.metadata.labels // {}),"
            "    created_at: .metadata.creation_timestamp"
            "  },"
            "  __owner_refs: [.metadata.owner_references[]? | {kind: .kind, name: .name, uid: .uid}]"
            "}"
        ),
    },
    "k8s_pod": {
        "target_blueprint_id": "k8s-pod",
        "jq_expression": (
            "{"
            '  identifier: ("k8s-pod-" + .__cluster + "-" + .metadata.namespace + "-" + .metadata.name),'
            "  title: .metadata.name,"
            '  owner: ["system"],'
            "  properties: {"
            "    namespace: .metadata.namespace,"
            "    cluster: .__cluster,"
            "    phase: .status.phase,"
            "    node_name: (.spec.node_name // null),"
            "    restart_count: ([.status.container_statuses[]?.restart_count] | add // 0),"
            "    container_count: (.spec.containers | length),"
            "    ready_containers: ([.status.container_statuses[]? | select(.ready == true)] | length),"
            "    labels: (.metadata.labels // {}),"
            "    created_at: .metadata.creation_timestamp"
            "  },"
            "  __owner_refs: [.metadata.owner_references[]? | {kind: .kind, name: .name, uid: .uid}]"
            "}"
        ),
    },
    "k8s_service": {
        "target_blueprint_id": "k8s-service",
        "jq_expression": (
            "{"
            '  identifier: ("k8s-svc-" + .__cluster + "-" + .metadata.namespace + "-" + .metadata.name),'
            "  title: .metadata.name,"
            '  owner: ["system"],'
            "  properties: {"
            "    namespace: .metadata.namespace,"
            "    cluster: .__cluster,"
            "    service_type: (.spec.type // null),"
            "    cluster_ip: (.spec.cluster_ip // null),"
            "    ports: (.spec.ports // []),"
            "    selector: (.spec.selector // {}),"
            "    labels: (.metadata.labels // {}),"
            "    created_at: .metadata.creation_timestamp"
            "  }"
            "}"
        ),
    },
    "k8s_statefulset": {
        "target_blueprint_id": "k8s-statefulset",
        "jq_expression": (
            "{"
            '  identifier: ("k8s-sts-" + .__cluster + "-" + .metadata.namespace + "-" + .metadata.name),'
            "  title: .metadata.name,"
            '  owner: ["system"],'
            "  properties: {"
            "    namespace: .metadata.namespace,"
            "    cluster: .__cluster,"
            "    replicas_desired: (.spec.replicas // 0),"
            "    replicas_ready: (.status.ready_replicas // 0),"
            "    service_name: (.spec.service_name // null),"
            "    conditions: (.status.conditions // []),"
            "    labels: (.metadata.labels // {}),"
            "    created_at: .metadata.creation_timestamp"
            "  }"
            "}"
        ),
    },
    "k8s_daemonset": {
        "target_blueprint_id": "k8s-daemonset",
        "jq_expression": (
            "{"
            '  identifier: ("k8s-ds-" + .__cluster + "-" + .metadata.namespace + "-" + .metadata.name),'
            "  title: .metadata.name,"
            '  owner: ["system"],'
            "  properties: {"
            "    namespace: .metadata.namespace,"
            "    cluster: .__cluster,"
            "    desired_number_scheduled: (.status.desired_number_scheduled // 0),"
            "    current_number_scheduled: (.status.current_number_scheduled // 0),"
            "    number_ready: (.status.number_ready // 0),"
            "    conditions: (.status.conditions // []),"
            "    labels: (.metadata.labels // {}),"
            "    created_at: .metadata.creation_timestamp"
            "  }"
            "}"
        ),
    },
    "k8s_job": {
        "target_blueprint_id": "k8s-job",
        "jq_expression": (
            "{"
            '  identifier: ("k8s-job-" + .__cluster + "-" + .metadata.namespace + "-" + .metadata.name),'
            "  title: .metadata.name,"
            '  owner: ["system"],'
            "  properties: {"
            "    namespace: .metadata.namespace,"
            "    cluster: .__cluster,"
            "    completions: (.spec.completions // 1),"
            "    succeeded: (.status.succeeded // 0),"
            "    failed: (.status.failed // 0),"
            "    active: (.status.active // 0),"
            "    conditions: (.status.conditions // []),"
            "    labels: (.metadata.labels // {}),"
            "    start_time: (.status.start_time // null),"
            "    completion_time: (.status.completion_time // null),"
            "    created_at: .metadata.creation_timestamp"
            "  },"
            "  __owner_refs: [.metadata.owner_references[]? | {kind: .kind, name: .name, uid: .uid}]"
            "}"
        ),
    },
    "k8s_cronjob": {
        "target_blueprint_id": "k8s-cronjob",
        "jq_expression": (
            "{"
            '  identifier: ("k8s-cj-" + .__cluster + "-" + .metadata.namespace + "-" + .metadata.name),'
            "  title: .metadata.name,"
            '  owner: ["system"],'
            "  properties: {"
            "    namespace: .metadata.namespace,"
            "    cluster: .__cluster,"
            "    schedule: .spec.schedule,"
            "    suspend: (.spec.suspend // false),"
            "    last_schedule_time: (.status.last_schedule_time // null),"
            "    active_jobs: ((.status.active // []) | length),"
            "    labels: (.metadata.labels // {}),"
            "    created_at: .metadata.creation_timestamp"
            "  }"
            "}"
        ),
    },
}
