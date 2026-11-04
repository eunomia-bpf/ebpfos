# arena-atomic-stress-clang18-20261001.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Reviewed 2026-10-10. Raw entry: `results/arena-atomic-stress-clang18-20261001.tar.gz`; named run date 2026-10-01; stored allocation 417,792 bytes.

Four-vCPU KVM arena-word arithmetic probe, starting at 11, with a separate relaxed atomic-load compilation probe.

Four workers made 100 fetch-add calls each: final value 412, zero duplicate/out-of-range values and zero missing values. Serial add/subtract and runtime-zero reads also matched. The separate relaxed AtomicLoad still failed compilation.

These observations still describe the recorded compiler and image. They do not establish Linux refcount semantics, all concurrent schedules, or a relaxed-load replacement. The arena compatibility route was retired on October 6; this is historical feasibility evidence.

Existing analysis: [arena-atomic-rmw.md](../../../docs/history/toolchain-before-end-state/arena-compat-probes/arena-atomic-rmw.md). CSV extracts: [arena-atomic-stress-clang18-20261001.tar.gz.key-001.csv](arena-atomic-stress-clang18-20261001.tar.gz.key-001.csv).

Recorded summary:

```text
Booting from ROM...
ATOMIC_RESULT init=0 first=11 second=12 after_add=13 zero_before=13 old_sub=13 final=12 zero_after=12
ATOMIC_CONCURRENCY_RESULT workers=4 calls_each=100 final=412 duplicate_or_out_of_range=0 missing=0
ATOMIC_CONCURRENCY_PASS
ATOMIC_RMW_PASS
qemu_status=1
```
