"""Kubernetes StatefulSet blueprint definition."""

K8S_STATEFULSET_BLUEPRINT = {
    "identifier": "k8s-statefulset",
    "title": "Kubernetes StatefulSet",
    "description": "A Kubernetes StatefulSet for stateful applications with stable identities",
    "schema": {
        "properties": {
            "namespace": {"type": "string", "title": "Namespace"},
            "cluster": {"type": "string", "title": "Cluster"},
            "replicas_desired": {"type": "number", "title": "Desired Replicas"},
            "replicas_ready": {"type": "number", "title": "Ready Replicas"},
            "service_name": {"type": "string", "title": "Governing Service Name"},
            "conditions": {"type": "array", "title": "StatefulSet Conditions"},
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
