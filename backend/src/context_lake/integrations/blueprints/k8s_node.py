"""Kubernetes Node blueprint definition."""

K8S_NODE_BLUEPRINT = {
    "identifier": "k8s-node",
    "title": "Kubernetes Node",
    "description": "A Kubernetes cluster node providing compute resources",
    "schema": {
        "properties": {
            "name": {"type": "string", "title": "Name"},
            "cluster": {"type": "string", "title": "Cluster"},
            "labels": {"type": "object", "title": "Labels"},
            "conditions": {
                "type": "array",
                "title": "Node Conditions -- Ready/MemoryPressure/DiskPressure/PIDPressure per D-03",
            },
            "capacity_cpu": {"type": "string", "title": "Capacity CPU"},
            "capacity_memory": {"type": "string", "title": "Capacity Memory"},
            "allocatable_cpu": {"type": "string", "title": "Allocatable CPU"},
            "allocatable_memory": {"type": "string", "title": "Allocatable Memory"},
            "os_image": {"type": "string", "title": "OS Image"},
            "kernel_version": {"type": "string", "title": "Kernel Version"},
            "container_runtime": {"type": "string", "title": "Container Runtime"},
            "kubelet_version": {"type": "string", "title": "Kubelet Version"},
            "created_at": {"type": "string", "format": "datetime", "title": "Created At"},
        },
        "required": ["name", "cluster"],
    },
    "relations": {},
}
