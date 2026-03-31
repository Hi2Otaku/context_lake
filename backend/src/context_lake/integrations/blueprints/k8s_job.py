"""Kubernetes Job blueprint definition."""

K8S_JOB_BLUEPRINT = {
    "identifier": "k8s-job",
    "title": "Kubernetes Job",
    "description": "A Kubernetes Job running one or more Pods to completion",
    "schema": {
        "properties": {
            "namespace": {"type": "string", "title": "Namespace"},
            "cluster": {"type": "string", "title": "Cluster"},
            "completions": {"type": "number", "title": "Completions"},
            "succeeded": {"type": "number", "title": "Succeeded"},
            "failed": {"type": "number", "title": "Failed"},
            "active": {"type": "number", "title": "Active"},
            "conditions": {"type": "array", "title": "Job Conditions"},
            "labels": {"type": "object", "title": "Labels"},
            "start_time": {"type": "string", "format": "datetime", "title": "Start Time"},
            "completion_time": {
                "type": "string",
                "format": "datetime",
                "title": "Completion Time",
            },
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
