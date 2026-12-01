# lk-shared-cohort-20261004.tar.gz

Recorded 2026-10-10 from `results/lk-shared-cohort-20261004.tar.gz`. Run date 2026-10-04 (name); workstream LK; stored allocation 10,035,200 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/lk-native-routes/STATUS.md](../../../docs/history/toolchain-before-end-state/lk-native-routes/STATUS.md):

> Raw: `results/lk-shared-cohort-20261004/linked-five-final/console.log` and
> `summary.json`; standalone three-member epoch run: `vma-static-composed/`;
> global rejection/retry chain: `vma-global-kvm/`, `vma-left-static-kvm/`,
> `vma-left-helper-static-kvm/`; final object/layout: `vma-static/`.
> Same Clang/LLVM 18.1.3 and R generated-route image as the earlier package below.
> This is **five selected members of the pinned 1,031-function cohort**, not a
> full linked census or a new matching-image aggregate. Copy placement is the
> verified choice for this group; a measured copy-versus-L1-placement decision
> still needs the dynamic caller path. Observer-enabled execution is not a call
> cost measurement. S's 13.4–14.1 ns / 141–149 ns remain different-path references.
> Arena compat isolation is not verification.

Recorded command/input/tool observations:

- `lk-shared-cohort-20261004/vma-left-helper-static/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/lk-component-linker/route/retry.bc -o /workspaces/repository/results/lk-shared-cohort-20261004/vma-left-helper-static/component.o
- `lk-shared-cohort-20261004/vma-static/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/lk-component-linker/route/retry.bc -o /workspaces/repository/results/lk-shared-cohort-20261004/vma-static/component.o
- `lk-shared-cohort-20261004/vma-left-static/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/lk-component-linker/route/retry.bc -o /workspaces/repository/results/lk-shared-cohort-20261004/vma-left-static/component.o

Observed results (source statements, including failed attempts):

- `lk-shared-cohort-20261004/vma-left-helper-static/codegen.log`: LLVM ERROR: Not supported instr: <MCInst 26>
- `lk-shared-cohort-20261004/vma-static/codegen.log`: LLVM ERROR: Not supported instr: <MCInst 26>
- `lk-shared-cohort-20261004/vma-left-helper-static/layout.tsv`: rows=10
- `lk-shared-cohort-20261004/vma-left-helper-static/codegen.log`: 1.	Running pass 'Function Pass Manager' on module '/workspaces/repository/.build/lk-component-linker/route/retry.bc'.
- `lk-shared-cohort-20261004.tar.gz:artifact-counts`: regular_files=95
- `lk-shared-cohort-20261004.tar.gz:artifact-counts`: member_bytes=27595013
- `lk-shared-cohort-20261004.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=4

The extract contains 2,151 observation/field/table rows from 19 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 95 regular files and read 78 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [lk-shared-cohort-20261004.tar.gz.001.csv](lk-shared-cohort-20261004.tar.gz.001.csv).
