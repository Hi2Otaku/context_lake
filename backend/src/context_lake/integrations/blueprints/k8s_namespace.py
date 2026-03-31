"""Kubernetes Namespace blueprint definition."""

K8S_NAMESPACE_BLUEPRINT = {
    "identifier": "k8s-namespace",
    "title": "Kubernetes Namespace",
    "description": "A Kubernetes namespace providing scope for resources within a cluster",
    "schema": {
        "properties": {
            "name": {"type": "string", "title": "Name"},
            "cluster": {"type": "string", "title": "Cluster"},
            "labels": {"type": "object", "title": "Labels"},
            "annotations": {"type": "object", "title": "Annotations"},
            "status_phase": {
                "type": "string",
                "title": "Status Phase",
                "enum": ["Active", "Terminating"],
            },
            "created_at": {"type": "string", "format": "datetime", "title": "Created At"},
        },
        "required": ["name", "cluster"],
    },
    "relations": {},
}
