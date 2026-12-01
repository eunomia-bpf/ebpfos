# sc-native-regular-20261012

Recorded 2026-10-10 from `results/sc-native-regular-20261012`. Run date 2026-10-12 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/NATIVE-REGULAR-20261012.md](../../archive/experiments/sc-static-calls/NATIVE-REGULAR-20261012.md):

> # Original regular clock family
>
> Raw: `results/sc-native-regular-20261012/` (compressed, retained).
> Key CSV.
>
> | Rule | Functions newly admitted | Differential test |
> |---|---|---|
> | Shared-list registration of original `ktime_get`, `ktime_get_ts64`, `ktime_get_real_ts64`, with actual BTF prototypes | `__hrtimer_cb_get_time`, scoped KVM | Identical original caller object rejects on fifteen-entry image, loads on eighteen-entry image; twelve output/import controls pass |

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `sc-native-regular-20261012/contracts.serial.log.gz`: libbpf: prog 'native_control': BPF program load failed: -EACCES
- `sc-native-regular-20261012/contracts.serial.log.gz`: libbpf: prog 'native_control': failed to load: -EACCES
- `sc-native-regular-20261012/contracts.serial.log.gz`: /ktime_regular.o PASS rc=0 stage=load executed=false
- `sc-native-regular-20261012/matched-old.serial.log.gz`: NATIVE_CONTROL_FAILURES=0
- `sc-native-regular-20261012/matched-old.serial.log.gz`: qemu-system-x86_64: terminating on signal 15 from pid 3569120 (timeout)
- `sc-native-regular-20261012/originals-new.identity.json.gz`: elapsed_seconds=8.076746723614633

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 183 regular files and read 79 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [sc-native-regular-20261012.001.csv](sc-native-regular-20261012.001.csv).
