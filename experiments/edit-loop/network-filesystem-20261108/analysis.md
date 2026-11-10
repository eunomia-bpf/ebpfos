# Network and filesystem configurations on the persistent tree, 2026-11-08

Raw build outputs on the will tree were deleted on 2026-11-09 after the DiskPressure incident (spark-manage incident-logs/2026-11-09-will-diskpressure-ebpfos-relower.md). This keeps the results and step times.

- Network configuration: boot comparison passed at 20:07 UTC, BusyBox, virtio, network and console matching native. See results.csv.
- Filesystem configuration: load-and-export completed; the image panicked in initialize_tlbstate_and_flush because units reused across the configuration switch kept the network configuration's per-CPU offsets (fixed in 1e8959ff3c).

Limits: the network row has no generated function-table record; the counts come from the coordinator's metrics at the time.
