# lk-call-cost-20261004.tar.gz

Recorded 2026-10-10 from `results/lk-call-cost-20261004.tar.gz`. Run date 2026-10-04 (name); lane LK; stored allocation 7,897,088 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/lk-native-routes/STATUS.md](../../../docs/history/toolchain-before-end-state/lk-native-routes/STATUS.md):

> Raw: `results/lk-call-cost-20261004/{copy-kvm-clock,dynamic-kvm-clock}/`,
> `placement.json`, kernel configs/build log, earlier noisy runs and host checks.
> S's requested 13.4–14.1 ns in-program and 141–149 ns native references use a
> different image/body/path. Source-body preservation, private collector maps,
> missing/duplicate samples and image/clock mismatch refusals pass host tests.

Recorded command/input/tool observations:

- `lk-call-cost-20261004/leaf-build/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/lk-component-linker/route/component.bc -o /workspaces/repository/results/lk-call-cost-20261004/leaf-build/component.o
- `lk-call-cost-20261004/copy-build/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/lk-component-linker/route/component.bc -o /workspaces/repository/results/lk-call-cost-20261004/copy-build/component.o
- `lk-call-cost-20261004/dynamic-build/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/lk-component-linker/route/component.bc -o /workspaces/repository/results/lk-call-cost-20261004/dynamic-build/component.o

Observed results (source statements, including failed attempts):

- `lk-call-cost-20261004/leaf-build/codegen.log`: LLVM ERROR: Not supported instr: <MCInst 26>
- `lk-call-cost-20261004/copy-build/codegen.log`: LLVM ERROR: Not supported instr: <MCInst 26>
- `lk-call-cost-20261004/leaf-build/layout.tsv`: rows=6
- `lk-call-cost-20261004/leaf-build/codegen.log`: 1.	Running pass 'Function Pass Manager' on module '/workspaces/repository/.build/lk-component-linker/route/component.bc'.
- `lk-call-cost-20261004.tar.gz:artifact-counts`: regular_files=149
- `lk-call-cost-20261004.tar.gz:artifact-counts`: member_bytes=24692470
- `lk-call-cost-20261004.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=3

The extract contains 47,490 observation/field/table rows from 47 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 149 regular files and read 124 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- lk-call-cost-20261004/copy-build/timings.tsv: no unambiguous named header; cells retained by position, column meanings need review
- lk-call-cost-20261004/dynamic-build/timings.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [lk-call-cost-20261004.tar.gz.001.csv](lk-call-cost-20261004.tar.gz.001.csv), [lk-call-cost-20261004.tar.gz.002.csv](lk-call-cost-20261004.tar.gz.002.csv), [lk-call-cost-20261004.tar.gz.003.csv](lk-call-cost-20261004.tar.gz.003.csv), [lk-call-cost-20261004.tar.gz.004.csv](lk-call-cost-20261004.tar.gz.004.csv), [lk-call-cost-20261004.tar.gz.005.csv](lk-call-cost-20261004.tar.gz.005.csv).
