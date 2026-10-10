# arena-reserved-page-20261001.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Reviewed 2026-10-10. Raw entry: `results/arena-reserved-page-20261001.tar.gz`; named run date 2026-10-01; stored allocation 376,832 bytes.

Four-vCPU KVM two-page arena probe reserving one page and allocating its neighbor.

Reservation returned zero; reserved-page read and store/read returned zero, allocation of that page failed (alloc_guard=0), and the neighbor allocated and read 41.

Reservation excluded allocation but did not trap invalid memory accesses. This historical limitation still bounds the recorded probe; the compatibility route is retired.

Existing analysis: [arena-reserved-page.md](../../../docs/history/toolchain-before-end-state/arena-compat-probes/arena-reserved-page.md), [reserved-arena-guard.md](../../../docs/lessons/reserved-arena-guard.md). CSV extracts: [arena-reserved-page-20261001.tar.gz.key-001.csv](arena-reserved-page-20261001.tar.gz.key-001.csv).

Recorded summary:

```text
ARENA_RESERVE_RESULT reserve=0 guard_read=0 guard_write_then_read=0 alloc_guard=0 alloc_first=41
ARENA_RESERVE_PASS
qemu_status=1
```
