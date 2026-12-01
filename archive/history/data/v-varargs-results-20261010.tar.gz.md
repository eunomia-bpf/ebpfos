# v-varargs-results-20261010.tar.gz

Recorded 2026-10-10 from `results/v-varargs-results-20261010.tar.gz`. Run date 2026-10-10 (name); workstream V; stored allocation 13,455,360 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/v-verifier/VARARGS-RESULTS-20261010.md](../../../experiments/v-verifier/VARARGS-RESULTS-20261010.md):

> CSV extract. Raw:
> `results/v-varargs-results-20261010/`, archived as
> `results/v-varargs-results-20261010.tar.gz`. Only the two touched callers ran
> through WK's compiler stages (`linux-final-commands.json`); no Linux load loop
> or whole-image round. Three source prototypes were inspected during selection.
> The completed WK table still predates the scalar regression fix; no new
> V-owned regression has been measured since it.

Recorded command/input/tool observations:

- `v-varargs-results-20261010/14296-after/assembly.log`: 0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261010T073245Z/kop-bindings.so -load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261010T073245Z/assembly.so -passes=ebpfos-koperation-bindings,p-x86-lower,verify /workspaces/repository/results/v-varargs-results-20261010/14296-after/idioms.bc -o /workspaces/repository/results/v-varargs-results-20261010/14296-after/assembly.bc
- `v-varargs-results-20261010/14296-before/assembly.log`: 0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261010T073245Z/kop-bindings.so -load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261010T073245Z/assembly.so -passes=ebpfos-koperation-bindings,p-x86-lower,verify /workspaces/repository/results/v-varargs-results-20261010/14296-before/idioms.bc -o /workspaces/repository/results/v-varargs-results-20261010/14296-before/assembly.bc
- `v-varargs-results-20261010/5281-after/assembly.log`: 0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261010T073245Z/kop-bindings.so -load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261010T073245Z/assembly.so -passes=ebpfos-koperation-bindings,p-x86-lower,verify /workspaces/repository/results/v-varargs-results-20261010/5281-after/idioms.bc -o /workspaces/repository/results/v-varargs-results-20261010/5281-after/assembly.bc

Observed results (source statements, including failed attempts):

- `v-varargs-results-20261010/14296-after/assembly.log`: LLVM ERROR: EBPFOS_TYPE_BTF required for KOperation bindings
- `v-varargs-results-20261010/14296-before/assembly.log`: LLVM ERROR: EBPFOS_TYPE_BTF required for KOperation bindings
- `v-varargs-results-20261010/14296-after/assembly.log`: 0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261010T073245Z/kop-bindings.so -load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261010T073245Z/assembly.so -passes=ebpfos-koperation-bindings,p-x86-lower,verify /workspaces/repository/results/v-varargs-results-20261010/14296-after/idioms.bc -o /workspaces/repository/results/v-varargs-results-20261010/14296-after/assembly.bc
- `v-varargs-results-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=26
- `v-varargs-results-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=4
- `v-varargs-results-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_1=4

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 351 regular files and read 172 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [v-varargs-results-20261010.tar.gz.001.csv](v-varargs-results-20261010.tar.gz.001.csv).
