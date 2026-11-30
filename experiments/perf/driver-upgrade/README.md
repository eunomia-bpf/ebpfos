# Continuing traffic over virtual devices

This family establishes the traffic and integrity baseline for live device experiments: continuing HTTP connections on two virtio NICs, Redis writes, replication and exact key checks.

[Job908](analysis.md) records3,103.33selected HTTP ops/s,3,122.07peer HTTP ops/s and3,946.80Redis SET ops/s. Worker errors, connection-identity changes and replication resynchronizations are0;4,000key/value checks match. Its largest response gap is43.50ms. No driver switch occurred in this run, so that gap is a traffic-window observation rather than a switch pause. Jobs906/907 and all nine service rows remain in [results.csv](results.csv).

Run one baseline through the current shared network runner:

```sh
python3 -m tools.eval.workloads.network --tree /workspaces/store/trees/edit-loop-native --applications /workspaces/store/apps/static --run device-traffic-example --image native --seconds 30 --guest-vcpus 4 --memory-mib 2048
```

Add `--dry-run` for host preparation. The current runner consumes retained images and static application binaries. Original raw roots are `/workspaces/store/trees/edit-loop-native/raw/driver-upgrade/20261114-cs2-net-native-v1`, `20261114-cs2-net-aot-v1` and `20261114-cs2-net-aot-v2`. The report preserves the actual kernel, NIC identities, workload windows and per-worker records. These readiness runs do not establish per-device version isolation or a completed driver-upgrade experiment.
