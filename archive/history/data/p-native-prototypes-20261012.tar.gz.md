# p-native-prototypes-20261012.tar.gz

Recorded 2026-10-10 from `results/p-native-prototypes-20261012.tar.gz`. Run date 2026-10-12 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/native-prototypes-20261012.md](../../../experiments/p-asm-files/native-prototypes-20261012.md):

> # Original assembly declarations
>
> Raw: `results/p-native-prototypes-20261012/` (gzip throughout).
> Key CSV.
>
> | Rule | Functions newly admitted | Differential test |
> |---|---:|---|
> | Capture original C declarations as typed variables; read their function-pointer prototypes | 0 claimed | Host: 15 BTF/LLVM shapes and native-symbol relocations agree; KVM/registration pending |

Recorded command/input/tool observations:

- `p-native-prototypes-20261012/reader-build-command.txt.gz`: clang++-18 -O2 tools/componentizer/native_set/boundary_census.cpp -I .build/p-native-fpu-20261012/include -o .build/p-native-prototypes-20261012/boundary-census $(llvm-config-18 --cxxflags --ldflags --libs object support) -std=c++17 -l:libbpf.so.1

Observed results (source statements, including failed attempts):

- `p-native-prototypes-20261012/initial-alias-comparison.json.gz`: verdict=failed

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 25 regular files and read 20 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-native-prototypes-20261012.tar.gz.001.csv](p-native-prototypes-20261012.tar.gz.001.csv).
