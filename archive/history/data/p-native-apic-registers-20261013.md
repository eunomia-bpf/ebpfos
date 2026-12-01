# p-native-apic-registers-20261013

Recorded 2026-10-10 from `results/p-native-apic-registers-20261013`. Run date 2026-10-13 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/native-apic-registers-20261013.md](../../../experiments/p-asm-files/native-apic-registers-20261013.md):

> # APIC register bulk handoff, 2026-10-13
>
> Raw: `results/p-native-apic-registers-20261013/`; key CSV, 57 failed declarations.
>
> | Rule | Functions newly admitted | Differential test |
> |---|---|---|
> | Bulk original APIC register boundaries, BTF prototypes and configured scalar bounds | 0 measured; three native entries added | None for unchanged native bodies; one owned KVM registration boot returns 0 |
> | Scoped caller readback with the existing compiler | 0; 33 graph-reference roots retain byte-identical output, 97 native sites and zero additional direct imports | LLVM verifies both arms; code-value/dispatch obligations remain SC; zero-effect inline candidate withdrawn |

Recorded command/input/tool observations:

- `p-native-apic-registers-20261013/registration/initcalls.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026
- `p-native-apic-registers-20261013/registration/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026

Observed results (source statements, including failed attempts):

- `p-native-apic-registers-20261013/postlink-selection.json.gz`: entries[15].status=failed
- `p-native-apic-registers-20261013/postlink-selection.json.gz`: entries[27].status=failed
- `p-native-apic-registers-20261013/postlink-selection.json.gz`: entries[0].status=existing
- `p-native-apic-registers-20261013/postlink-selection.json.gz`: entries[1].status=existing
- `p-native-apic-registers-20261013/postlink-selection.json.gz`: entries[2].status=existing
- `p-native-apic-registers-20261013/registration/initcalls.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `p-native-apic-registers-20261013/registration/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `p-native-apic-registers-20261013/registration/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 93 regular files and read 66 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- p-native-apic-registers-20261013/native-apic-registers-20261013.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [p-native-apic-registers-20261013.001.csv](p-native-apic-registers-20261013.001.csv).
