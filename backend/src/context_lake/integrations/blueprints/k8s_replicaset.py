"""Kubernetes ReplicaSet blueprint definition."""

K8S_REPLICASET_BLUEPRINT = {
    "identifier": "k8s-replicaset",
    "title": "Kubernetes ReplicaSet",
    "description": "A Kubernetes ReplicaSet ensuring a specified number of pod replicas",
    "schema": {
        "properties": {
            "namespace": {"type": "string", "title": "Namespace"},
            "cluster": {"type": "string", "title": "Cluster"},
            "replicas_desired": {"type": "number", "title": "Desired Replicas"},
            "replicas_ready": {"type": "number", "title": "Ready Replicas"},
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
        "deployment": {
            "target": "k8s-deployment",
            "title": "Owner Deployment",
            "on_delete": "CASCADE",
        },
    },
}
