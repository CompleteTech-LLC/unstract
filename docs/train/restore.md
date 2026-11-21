# Train Unstract recovery

The Train deployment depends on this Unstract fork. The Train workspace
recorded base release `v0.187.2`, the rootless Podman runtime, and shared
Caddy ingress. The Compose template captures the local deployment layout.
Confirm matching images and recoverable data before restoring. The template
still needs a workload restore test with the matching backup generation.

## Compose setup

Copy the [Train overlay template](../../docker/compose.train.example.yml)
to the private `docker/compose.train.yaml`. In the local Compose environment,
set `COMPOSE_PROJECT_NAME` to the backed-up project name, set
`UNSTRACT_PODMAN_SOCKET` to the absolute socket path, and set
`UNSTRACT_INGRESS_HOSTNAME` to the routed hostname. The listener defaults to
loopback. Set `UNSTRACT_INGRESS_BIND` and `UNSTRACT_INGRESS_PORT` from the
private ingress configuration if Caddy reaches the listener on another address.

From the `docker/` directory, validate the project using a Compose version
that supports `!reset` and `!override`. The overlay clears the base's
`include` so Compose can merge the essentials and service changes together.
Pass the essentials file as the first layer.

```sh
docker compose -f docker-compose-dev-essentials.yaml -f docker-compose.yaml \
  -f compose.train.yaml config --quiet
```

Use the verified Compose layer order for the matching health check overlays.
Verify container image revisions and bind sources. Bring up the stack on
isolated networking before testing ingress, backend, runner and worker.

## Persistent state

Take a consistent rootless-volume backup of PostgreSQL, MinIO, and the
other persisted services declared in the selected Compose project.
Preserve `docker/workflow_data` and the bound reverse-proxy and frontend
configuration. Store runtime settings, private authentication material,
and workflow data with that backup. Reconcile volume names against the
Compose project and restore each service with the verified image and schema.
Test a synthetic document/workflow end to end, and preserve the old
volumes and Caddy configuration for rollback.
