"""Kubernetes Deployment blueprint definition."""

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
            "strategy": {
                "type": "string",
                "title": "Update Strategy",
                "enum": ["RollingUpdate", "Recreate"],
            },
            "conditions": {
                "type": "array",
                "title": "Deployment Conditions -- Available/Progressing/ReplicaFailure per D-03",
            },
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
