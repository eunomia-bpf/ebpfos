# p-native-symbols-20261012.tar.gz

Recorded 2026-10-10 from `results/p-native-symbols-20261012.tar.gz`. Run date 2026-10-12 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/native-symbols-20261012.md](../../../experiments/p-asm-files/native-symbols-20261012.md):

> # Selected native bodies and prototypes
>
> Raw: `results/p-native-symbols-20261012/` (compressed host diagnostics).
> Key CSV.
>
> | Rule / source correction | Functions newly admitted | Differential test |
> |---|---:|---|
> | Read ELF bodies alongside BTF for all 172 declared names | 0 claimed | Host only: 81 symbol records per image agree with GNU nm; BTF descriptions unchanged |
> | Memory aliases share the public entry; local fallbacks stay inside its CPU dispatcher | 0 claimed | Source and two-image ELF checks; KVM pending SC/WK |

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-native-symbols-20261012/checks.json.gz`: canonical.symbol_read_errors=0
- `p-native-symbols-20261012/checks.json.gz`: l1-23.symbol_read_errors=0
- `p-native-symbols-20261012/duplicate-and-absent.json.gz`: [0].elf_symbol_read_errors=0
- `p-native-symbols-20261012/duplicate-and-absent.json.gz`: [1].elf_symbol_read_errors=0
- `p-native-symbols-20261012/duplicate-and-absent.json.gz`: [2].elf_symbol_read_errors=0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 13 regular files and read 8 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-native-symbols-20261012.tar.gz.001.csv](p-native-symbols-20261012.tar.gz.001.csv).
