# arena-atomic-constantzero-final-clang19-20261001.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Reviewed 2026-10-10. Raw entry: `results/arena-atomic-constantzero-final-clang19-20261001.tar.gz`; named run date 2026-10-01; stored allocation 376,832 bytes.

Four-vCPU KVM arena-word arithmetic probe, starting at 11, with a separate relaxed atomic-load compilation probe.

Clang 19 selected atomic OR for literal zero; admission failed with errno 13 and the arena atomic-store refusal. The separate relaxed AtomicLoad failed instruction selection. These are separate failures.

These observations still describe the recorded compiler and image. They do not establish Linux refcount semantics, all concurrent schedules, or a relaxed-load replacement. The arena compatibility route was retired on October 6; this is historical feasibility evidence.

Existing analysis: [arena-atomic-rmw.md](../../../docs/history/toolchain-before-end-state/arena-compat-probes/arena-atomic-rmw.md). CSV extracts: [arena-atomic-constantzero-final-clang19-20261001.tar.gz.key-001.csv](arena-atomic-constantzero-final-clang19-20261001.tar.gz.key-001.csv).

Recorded summary:

```text
ATOMIC_LOAD_FAIL errno=13
qemu_status=3
```
