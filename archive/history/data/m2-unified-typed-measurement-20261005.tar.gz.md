# m2-unified-typed-measurement-20261005.tar.gz

Recorded 2026-10-10 from `results/m2-unified-typed-measurement-20261005.tar.gz`. Run date 2026-10-05 (name); workstream M2; stored allocation 5,332,992 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md):

> The latest scalar build and stock-load checkpoint find **0/82** deleted paths
> present; raw `results/m2-unified-typed-measurement-20261005/{python-start,python-final,report/python}/`.
> The new reporter joins compiler outcomes, stock verdict TSV and guest logs;
> its regexes operate on execution logs only. The retained C loader is copied
> whole, and the shell/Python harness only assembles rootfs files, launches KVM
> and parses its output. No C, IR or ELF is produced or rewritten by Python.
> V and I comparisons consume frozen completed records; no deleted generator
> is restored or invoked. No product Python reappearance was found in the
> inspected compiler/runtime orchestration updates.

Recorded command/input/tool observations:

- `m2-unified-typed-measurement-20261005/v-recorded/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026
- `m2-unified-typed-measurement-20261005/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026
- `m2-unified-typed-measurement-20261005/compiler-versions.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `m2-unified-typed-measurement-20261005/v-recorded/guest.log`: libbpf: failed to find BTF for extern 'jiffies': -2
- `m2-unified-typed-measurement-20261005/v-recorded/guest.log`: OPEN_FAIL -2
- `m2-unified-typed-measurement-20261005/LOAD-SCOPE.md`: Stock load checkpoint of the actual 13 compiler-emitted objects from the full 1,031-function recipe. No second route/provider build, no candidate filtering, no component flag or bytecode editing. Pinned canonical image and libbpf cc0b. All accepted objects are closed after their measured load: none is published, substituted or credited as running. The retained C loader is copied whole from V; the orchestration runner uses normal poweroff instead of the pinned unsupported ioperm exit helper. Work rootfs/initramfs remain in .build/m2-unified/stock17c. Manifest mode closure is the retained wire key only; the compiler units use the per-
- `m2-unified-typed-measurement-20261005/qemu-exit-code.txt`: 0
- `m2-unified-typed-measurement-20261005/config.json`: whole_steps[0].passes=ebpfos-indirect-candidates,verify
- `m2-unified-typed-measurement-20261005/report/round.md`: Full classes and per-function outcomes: `results/m2-unified-typed-measurement-20261005/report/summary.json`, `results/m2-unified-typed-measurement-20261005/report/end-to-end.tsv`.
- `m2-unified-typed-measurement-20261005/bindings.tsv`: rows=277981
- `m2-unified-typed-measurement-20261005/python-start/restored.tsv`: rows=0

The extract contains 1,931 observation/field/table rows from 35 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 1,781 regular files and read 55 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [m2-unified-typed-measurement-20261005.tar.gz.001.csv](m2-unified-typed-measurement-20261005.tar.gz.001.csv).
