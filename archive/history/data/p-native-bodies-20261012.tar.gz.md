# p-native-bodies-20261012.tar.gz

Recorded 2026-10-10 from `results/p-native-bodies-20261012.tar.gz`. Run date 2026-10-12 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/native-bodies-20261012.md](../../../experiments/p-asm-files/native-bodies-20261012.md):

> # Original inline body emission
>
> Raw: `results/p-native-bodies-20261012/` (gzip throughout).
> Key CSV.
>
> | Rule | Functions newly admitted | Differential test |
> |---|---:|---|
> | Retain original header functions by taking their addresses in one configured build | 0 claimed; 86 bodies/prototypes emitted across 21 source families | Host ELF/FUNC/VAR/LLVM checks pass; KVM/registration pending |

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-native-bodies-20261012/initial-bool-comparison.json.gz`: verdict=failed on arch_test_and_set_bit
- `p-native-bodies-20261012/functions-readback.json.gz`: [0].elf_symbol_read_errors=0
- `p-native-bodies-20261012/functions-readback.json.gz`: [1].elf_symbol_read_errors=0
- `p-native-bodies-20261012/registered-image-readback.json.gz`: [83].elf_symbol_read_errors=0
- `p-native-bodies-20261012/registered-image-readback.json.gz`: [84].elf_symbol_read_errors=0
- `p-native-bodies-20261012/registered-image-readback.json.gz`: [85].elf_symbol_read_errors=0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 21 regular files and read 18 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-native-bodies-20261012.tar.gz.001.csv](p-native-bodies-20261012.tar.gz.001.csv).
