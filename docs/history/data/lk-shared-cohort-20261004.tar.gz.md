# lk-shared-cohort-20261004.tar.gz

Recorded 2026-10-10 from `results/lk-shared-cohort-20261004.tar.gz`. Run date 2026-10-04 (name); lane LK; stored allocation 10,035,200 bytes.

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
- `lk-shared-cohort-20261004/vma-left-helper-static/codegen.log`: 1.	Running pass 'Function Pass Manager' on module '/workspaces/repository/.build/lk-component-linker/route/retry.bc'.
- `lk-shared-cohort-20261004/vma-left-helper-static/codegen.log`: 2.	Running pass 'BPF Assembly Printer' on function '@can_vma_merge_left'
- `lk-shared-cohort-20261004/vma-global/source-calls.tsv`: counts.kind.compiled_direct=2
- `lk-shared-cohort-20261004/vma-global/calls.tsv`: counts.kind.compiled_direct=11
- `lk-shared-cohort-20261004/vma-global/calls.tsv`: counts.kind.import_boundary=4

The extract contains 2,147 observation/field/table rows from 18 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 95 regular files and read 77 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

CSV extracts: [lk-shared-cohort-20261004.tar.gz.001.csv](lk-shared-cohort-20261004.tar.gz.001.csv).
