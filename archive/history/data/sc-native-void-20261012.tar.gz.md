# sc-native-void-20261012.tar.gz

Recorded 2026-10-10 from `results/sc-native-void-20261012.tar.gz`. Run date 2026-10-12 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/NATIVE-VOID-20261012.md](../../archive/experiments/sc-static-calls/NATIVE-VOID-20261012.md):

> # Original void inline boundaries
>
> Raw: `results/sc-native-void-20261012/` (compressed, retained).
> Key CSV.
>
> | Rule | Functions newly admitted | Differential test |
> |---|---:|---|
> | Restore complete zero-argument void inline source frames; register original IRQ-disable body | `play_dead_common`, scoped; WK pending | 56 host checks; five original frames restored, three callers emit BPF |
> | Bind the exact destination of existing atomic32/64 descriptors before load | Same admission, counted once | Identical original object admits with its source-derived row and rejects with an empty table; 36 existing and seven malformed-footprint controls pass |
> | Keep stock destructive permission and native import filtering | 0 separately credited | Valid IRQ-disable caller admits; missing `CAP_SYS_BOOT` and ordinary imports reject |

Recorded command/input/tool observations:

- `sc-native-void-20261012/host-before.log.gz`: 0.	Program arguments: opt -load-pass-plugin=/tmp/native-set-compiler/btf-inline-types.so -passes=ebpfos-native-set,verify /tmp/tmpdelggc68/void-inline-source.bc -o /tmp/tmpdelggc68/void-inline-import.bc
- `sc-native-void-20261012/play_dead_common-before.log.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=/tmp/native-set-compiler/btf-inline-types.so -passes=ebpfos-native-set,verify /workspaces/repository/.build/sc-native-void-20261012/original/1946.bc -o /workspaces/repository/.build/sc-native-void-20261012/play_dead_common/before.bc
- `sc-native-void-20261012/mwait_idle-before.log.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=/tmp/native-set-compiler/btf-inline-types.so -passes=ebpfos-native-set,verify /workspaces/repository/.build/sc-native-void-20261012/original/1316.bc -o /workspaces/repository/.build/sc-native-void-20261012/mwait_idle/before.bc

Observed results (source statements, including failed attempts):

- `sc-native-void-20261012/callers-initial-failure.log.gz`: ImportError: dynamic module does not define module export function (PyInit_types)
- `sc-native-void-20261012/guest-controller.log.gz`: /play_dead_common.o FAIL rc=-13 stage=load executed=false
- `sc-native-void-20261012/registered-void.identity.json.gz`: elapsed_seconds=8.042504475452006
- `sc-native-void-20261012/atomic-controls.log.gz`: wrong_descriptor no grant PASS
- `sc-native-void-20261012/guest-authorized-controller.log.gz`: /irq_disable_ordinary_import_filtered.o PASS rc=-13 stage=load executed=false
- `sc-native-void-20261012/guest-authorized-controller.log.gz`: NATIVE_CONTROL_FAILURES=0
- `sc-native-void-20261012/authorized-void.identity.json.gz`: elapsed_seconds=7.072037230245769

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 102 regular files and read 52 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [sc-native-void-20261012.tar.gz.001.csv](sc-native-void-20261012.tar.gz.001.csv).
