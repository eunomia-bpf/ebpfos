# r-current-set-20261003.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/r-current-set-20261003.tar.gz`. Run date 2026-10-03 (name); lane R; stored allocation 22,216,704 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/m2-busybox-set/current-task-helper-round.md](../../../experiments/m2-busybox-set/current-task-helper-round.md):

> Raw coverage and guest logs: `results/m2-busybox-current-helper-20261003/full/`.
> Previous coverage and guest log: `results/r-current-set-20261003/full/`.
> The generator's output for form 294 was checked before the full run. These are
> synthetic per-function entry loads; verifier admission is not live BusyBox
> execution, and arena isolation is not verification.

Recorded command/input/tool observations:

- `r-current-set-20261003/full/work/14351/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/r-current-set-20261003/full/work/14351/abi.bc -o /workspaces/repository/results/r-current-set-20261003/full/objects/14351.o
- `r-current-set-20261003/full/work/3551/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/r-current-set-20261003/full/work/3551/abi.bc -o /workspaces/repository/results/r-current-set-20261003/full/objects/3551.o
- `r-current-set-20261003/full/work/6345/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/r-current-set-20261003/full/work/6345/abi.bc -o /workspaces/repository/results/r-current-set-20261003/full/objects/6345.o
- `r-current-set-20261003/full/work/3162/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/r-current-set-20261003/full/work/3162/abi.bc -o /workspaces/repository/results/r-current-set-20261003/full/objects/3162.o
- `r-current-set-20261003/full/work/14314/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/r-current-set-20261003/full/work/14314/abi.bc -o /workspaces/repository/results/r-current-set-20261003/full/objects/14314.o
- `r-current-set-20261003/full/work/11507/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/r-current-set-20261003/full/work/11507/abi.bc -o /workspaces/repository/results/r-current-set-20261003/full/objects/11507.o
- `r-current-set-20261003/full/work/3404/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/r-current-set-20261003/full/work/3404/abi.bc -o /workspaces/repository/results/r-current-set-20261003/full/objects/3404.o
- `r-current-set-20261003/full/work/12813/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/r-current-set-20261003/full/work/12813/abi.bc -o /workspaces/repository/results/r-current-set-20261003/full/objects/12813.o

Observed results (source statements, including failed attempts):

- `r-current-set-20261003/full/work/14351/codegen.log`: LLVM ERROR: Not supported instr: <MCInst 26>
- `r-current-set-20261003/full/work/14351/codegen-asm.log`: <inline asm>:1:2: error: invalid register/token name
- `r-current-set-20261003/full/work/3551/codegen.log`: LLVM ERROR: Not supported instr: <MCInst 26>
- `r-current-set-20261003/full/work/6345/codegen.log`: LLVM ERROR: Not supported instr: <MCInst 26>
- `r-current-set-20261003/full/inventory/functions.tsv`: numeric.internal_calls.count=20774
- `r-current-set-20261003/full/inventory/functions.tsv`: numeric.donor_calls.count=20774
- `r-current-set-20261003/full/inventory/functions.tsv`: numeric.indirect_calls.count=20774
- `r-current-set-20261003/full/guests/0/qemu-exit-code.txt`: 0
- `r-current-set-20261003/full/work/14351/codegen.log`: 1.	Running pass 'Function Pass Manager' on module '/workspaces/repository/results/r-current-set-20261003/full/work/14351/abi.bc'.
- `r-current-set-20261003/full/machine-table.tsv`: counts.kind.asm=572
- `r-current-set-20261003/full/machine-table.tsv`: counts.kind.intrinsic=2
- `r-current-set-20261003/full/machine-table.tsv`: counts.kind.module_asm=384
- `r-current-set-20261003/full/machine-table.tsv`: counts.call_kind.call=563
- `r-current-set-20261003/full/machine-table.tsv`: counts.call_kind.callbr=11
- `r-current-set-20261003/full/machine-table.tsv`: counts.call_kind.module=384

The extract contains 17,300 observation/field/table rows from 120 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 3,989 regular files and read 3,805 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- r-current-set-20261003/full/whole-forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- r-current-set-20261003/full/preflight.tsv: no unambiguous named header; cells retained by position, column meanings need review
- r-current-set-20261003/full/guests/0/guest.log: 5270011 bytes of text not read
- r-current-set-20261003/full/work/14351/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- r-current-set-20261003/full/work/12813/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- r-current-set-20261003/full/work/13442/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- r-current-set-20261003/full/work/12456/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- r-current-set-20261003/full/work/13260/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review

115 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [r-current-set-20261003.tar.gz.key-001.csv](r-current-set-20261003.tar.gz.key-001.csv), [r-current-set-20261003.tar.gz.key-002.csv](r-current-set-20261003.tar.gz.key-002.csv).
