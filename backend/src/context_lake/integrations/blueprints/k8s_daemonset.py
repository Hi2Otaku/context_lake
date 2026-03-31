"""Kubernetes DaemonSet blueprint definition."""

K8S_DAEMONSET_BLUEPRINT = {
    "identifier": "k8s-daemonset",
    "title": "Kubernetes DaemonSet",
    "description": "A Kubernetes DaemonSet ensuring all nodes run a copy of a Pod",
    "schema": {
        "properties": {
            "namespace": {"type": "string", "title": "Namespace"},
            "cluster": {"type": "string", "title": "Cluster"},
            "desired_number_scheduled": {"type": "number", "title": "Desired Scheduled"},
            "current_number_scheduled": {"type": "number", "title": "Current Scheduled"},
            "number_ready": {"type": "number", "title": "Number Ready"},
            "conditions": {"type": "array", "title": "DaemonSet Conditions"},
            "labels": {"type": "object", "title": "Labels"},
            "created_at": {"type": "string", "format": "datetime", "title": "Created At"},
        },
        "required": ["namespace", "cluster"],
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
