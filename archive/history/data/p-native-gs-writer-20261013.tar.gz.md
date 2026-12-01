# p-native-gs-writer-20261013.tar.gz

Recorded 2026-10-10 from `results/p-native-gs-writer-20261013.tar.gz`. Run date 2026-10-13 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [docs/history/wk-runs/wk-native-gs-writer-handoff-20261013.md](../../../docs/history/wk-runs/wk-native-gs-writer-handoff-20261013.md):

> Raw host readback: `results/wk-20261013T025513Z/native-gs-writer-handoff-readback.json.gz`
> and `native-gs-writer-handoff-readback.py.gz`. CSV.
> P's saved registration boot remains under `results/p-native-gs-writer-20261013/`;
> its analysis and CSVs
> record the original body and scalar/context contracts.

Recorded command/input/tool observations:

- `p-native-gs-writer-20261013/registration/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026

Observed results (source statements, including failed attempts):

- `p-native-gs-writer-20261013/native-set.md.gz`: BTF-driven step and one image, list failed entries, then repair the largest
- `p-native-gs-writer-20261013/native-set.md.gz`: Next-boundary [bulk handoff and failed-entry CSV](../experiments/p-asm-files/native-bulk-20261013.md):
- `p-native-gs-writer-20261013/registration/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `p-native-gs-writer-20261013/registration/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `p-native-gs-writer-20261013/registration.serial.log.gz`: qemu-system-x86_64: terminating on signal 15 from pid 3972594 (timeout)
- `p-native-gs-writer-20261013/selection.json.gz`: entries[182].reason=flexible extent has no BTF contract
- `p-native-gs-writer-20261013/selection.json.gz`: entries[182].status=failed
- `p-native-gs-writer-20261013/selection.json.gz`: failed=66

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 59 regular files and read 39 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-native-gs-writer-20261013.tar.gz.001.csv](p-native-gs-writer-20261013.tar.gz.001.csv).
