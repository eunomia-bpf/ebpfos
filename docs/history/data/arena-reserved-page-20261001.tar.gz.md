# arena-reserved-page-20261001.tar.gz

Reviewed 2026-10-10. Raw entry: `results/arena-reserved-page-20261001.tar.gz`; named run date 2026-10-01; stored allocation 376,832 bytes.

Four-vCPU KVM two-page arena probe reserving one page and allocating its neighbor.

Reservation returned zero; reserved-page read and store/read returned zero, allocation of that page failed (alloc_guard=0), and the neighbor allocated and read 41.

Reservation excluded allocation but did not trap invalid memory accesses. This historical limitation still bounds the recorded probe; the compatibility route is retired.

Existing analysis: [arena-reserved-page.md](../../../docs/history/toolchain-before-end-state/arena-compat-probes/arena-reserved-page.md), [reserved-arena-guard.md](../../../docs/lessons/reserved-arena-guard.md). Supplementary extract: [arena-reserved-page-20261001.tar.gz.csv](arena-reserved-page-20261001.tar.gz.csv). The CSV preserves summary values and selected failure, version, input and identity observations. Repeated keys keep separate rows and source locations; QEMU exit values are recorded literally, not interpreted as generic success. Archive listing covered 9 regular files; images and objects were not extracted. Log observations use bounded head/tail previews, so the CSV line column is explicitly a preview coordinate, not a raw-file coordinate.

Recorded summary:

```text
ARENA_RESERVE_RESULT reserve=0 guard_read=0 guard_write_then_read=0 alloc_guard=0 alloc_first=41
ARENA_RESERVE_PASS
qemu_status=1
```
