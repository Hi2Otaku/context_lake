"""Kubernetes Service blueprint definition."""

K8S_SERVICE_BLUEPRINT = {
    "identifier": "k8s-service",
    "title": "Kubernetes Service",
    "description": "A Kubernetes Service exposing a set of Pods as a network service",
    "schema": {
        "properties": {
            "namespace": {"type": "string", "title": "Namespace"},
            "cluster": {"type": "string", "title": "Cluster"},
            "service_type": {
                "type": "string",
                "title": "Service Type",
                "enum": ["ClusterIP", "NodePort", "LoadBalancer", "ExternalName"],
            },
            "cluster_ip": {"type": "string", "title": "Cluster IP"},
            "ports": {"type": "array", "title": "Ports"},
            "selector": {"type": "object", "title": "Selector"},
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
