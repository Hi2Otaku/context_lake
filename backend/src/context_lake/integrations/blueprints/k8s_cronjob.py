"""Kubernetes CronJob blueprint definition."""

K8S_CRONJOB_BLUEPRINT = {
    "identifier": "k8s-cronjob",
    "title": "Kubernetes CronJob",
    "description": "A Kubernetes CronJob running Jobs on a schedule",
    "schema": {
        "properties": {
            "namespace": {"type": "string", "title": "Namespace"},
            "cluster": {"type": "string", "title": "Cluster"},
            "schedule": {"type": "string", "title": "Cron Schedule"},
            "suspend": {"type": "boolean", "title": "Suspended"},
            "last_schedule_time": {
                "type": "string",
                "format": "datetime",
                "title": "Last Schedule Time",
            },
            "active_jobs": {"type": "number", "title": "Active Jobs"},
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
