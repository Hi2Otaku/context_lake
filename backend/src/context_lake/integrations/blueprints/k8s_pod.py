"""Kubernetes Pod blueprint definition."""

K8S_POD_BLUEPRINT = {
    "identifier": "k8s-pod",
    "title": "Kubernetes Pod",
    "description": "A Kubernetes Pod -- the smallest deployable unit",
    "schema": {
        "properties": {
            "namespace": {"type": "string", "title": "Namespace"},
            "cluster": {"type": "string", "title": "Cluster"},
            "phase": {
                "type": "string",
                "title": "Pod Phase per D-03",
                "enum": ["Running", "Pending", "Failed", "Succeeded", "Unknown"],
            },
            "node_name": {"type": "string", "title": "Node Name"},
            "restart_count": {"type": "number", "title": "Restart Count"},
            "container_count": {"type": "number", "title": "Container Count"},
            "ready_containers": {"type": "number", "title": "Ready Containers"},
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
        "replicaset": {
            "target": "k8s-replicaset",
            "title": "Owner ReplicaSet",
            "on_delete": "CASCADE",
        },
        "node": {
            "target": "k8s-node",
            "title": "Node",
            "on_delete": "SET_NULL",
        },
    },
}
