# r-native-boot-20261005.tar.gz

Recorded 2026-10-10 from `results/r-native-boot-20261005.tar.gz`. Run date 2026-10-05 (name); workstream R; stored allocation 4,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/runtime-before-end-state/NATIVE-COHORT.md](../../../docs/history/runtime-before-end-state/NATIVE-COHORT.md):

> The de109 native attempt stopped after missing owner headers, duplicate weak
> bindings and a pre-init boot fault. On explicit resume, early serial output
> identified SIMD in generated pointer checks before kernel FPU setup. The C++
> binding pass now preserves native CPU/features/tuning, no-implicit-float and
> no-red-zone (`6928c24a`); six host tests include optimized checks without SIMD.
> The fixed c58 image boots and completes the measured KVM round above.
> Raw boot diagnosis: `results/r-native-boot-20261005/`.

Recorded command/input/tool observations:

- `r-native-boot-20261005/guest-wire.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Mon Oct  5 09:06:23 UTC 2026

Observed results (source statements, including failed attempts):

- `r-native-boot-20261005/guest-wire.log`: Unknown kernel command line parameters "nokaslr earlyprintk=serial,ttyS0,115200", will be passed to user space.
- `r-native-boot-20261005/guest-wire.log`: Oops: invalid opcode: 0000 [#1] SMP
- `r-native-boot-20261005/guest-wire.log`: Kernel panic - not syncing: Attempted to kill the idle task!

The extract contains 5 observation/field/table rows from 0 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 5 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [r-native-boot-20261005.tar.gz.001.csv](r-native-boot-20261005.tar.gz.001.csv).
