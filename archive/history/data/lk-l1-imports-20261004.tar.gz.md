# lk-l1-imports-20261004.tar.gz

Recorded 2026-10-10 from `results/lk-l1-imports-20261004.tar.gz`. Run date 2026-10-04 (name); workstream LK; stored allocation 10,121,216 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/lk-native-routes/README.md](../../../docs/history/toolchain-before-end-state/lk-native-routes/README.md):

> Compile the helper as a separate one-entry component, then compile the left
> and right callers with `route.py --component-imports results/lk-bridges.json`,
> excluding the helper from their members. The measured members need static
> policy. Put exporter, callers and the earlier leaf package in the package list.
> Run with `LK_IMPORT_BTF=.build/lk-component-linker/kvm/build/vmlinux` and
> `LK_PACKAGE_LIST=FILE`, alongside the same R providers. The runner checks actual
> ELF/image function types and M3 versions, then orders dependencies. Replacement
> changes the first package's handle while importer programs remain loaded.
> Source interface files are diagnostic contracts, not ownership proofs.
> See `results/lk-l1-imports-20261004/{composed-copy,composed-final}/` for the
> same-image three-copy versus one-copy evidence. Source-call timing follows below.

Recorded command/input/tool observations:

- `lk-l1-imports-20261004/callers-btf/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/lk-component-linker/route/component.bc -o /workspaces/repository/results/lk-l1-imports-20261004/callers-btf/component.o
- `lk-l1-imports-20261004/export-final/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/lk-component-linker/route/component.bc -o /workspaces/repository/results/lk-l1-imports-20261004/export-final/component.o
- `lk-l1-imports-20261004/callers-conservative/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/lk-component-linker/route/component.bc -o /workspaces/repository/results/lk-l1-imports-20261004/callers-conservative/component.o

Observed results (source statements, including failed attempts):

- `lk-l1-imports-20261004/callers-btf/codegen.log`: LLVM ERROR: Not supported instr: <MCInst 26>
- `lk-l1-imports-20261004/export-final/codegen.log`: LLVM ERROR: Not supported instr: <MCInst 26>
- `lk-l1-imports-20261004/callers-btf/layout.tsv`: rows=7
- `lk-l1-imports-20261004/callers-btf/codegen.log`: 1.	Running pass 'Function Pass Manager' on module '/workspaces/repository/.build/lk-component-linker/route/component.bc'.
- `lk-l1-imports-20261004.tar.gz:artifact-counts`: regular_files=125
- `lk-l1-imports-20261004.tar.gz:artifact-counts`: member_bytes=27570525
- `lk-l1-imports-20261004.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=4

The extract contains 2,563 observation/field/table rows from 32 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 125 regular files and read 113 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [lk-l1-imports-20261004.tar.gz.001.csv](lk-l1-imports-20261004.tar.gz.001.csv).
