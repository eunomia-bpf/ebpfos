# p-identity-20261003.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/p-identity-20261003.tar.gz`. Run date 2026-10-03 (name); lane P; stored allocation 127,139,840 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/m2-busybox-set/mfence-round.md](../../../experiments/m2-busybox-set/mfence-round.md):

> The matching BusyBox image and trace in `results/u-busybox-ipi-20261003/trace-final/` have SHA-256 `6660ff9e18aa5198ba5b05c5bcc414f9516faea62114288feeb297a5d66e0697`. The latest complete same-image census, `results/p-identity-20261003/full/coverage.tsv`, has **156/990 BPF compilations and 54/990 stock-verifier admissions**.

From [experiments/p-planner/BUSYBOX-IDENTITY-GLOBALS.md](../../../experiments/p-planner/BUSYBOX-IDENTITY-GLOBALS.md):

> The latest complete control is
> `results/u-busybox-dead-code-20261003/full/coverage.tsv`; this candidate is
> `results/p-identity-20261003/full/coverage.tsv`. Both select the same 990
> BusyBox-traced function names from the same Clang/LLVM 18.1.3 optimized IR and
> Linux 7.1.8 four-vCPU KVM image (SHA-256
> `6660ff9e18aa5198ba5b05c5bcc414f9516faea62114288feeb297a5d66e0697`).
> Both use the same generated form table, checked entry map, options, and pass
> source snapshots except `arena_abi_pass.cpp`; both guest batches ended with
> `F_GUEST_END`. The candidate kept BPF compilation at **156/990** and raised
> stock-verifier admissions from **53/990 to 54/990**, with no lost admissions.
> The only new pass is `memfd_check_seals_mmap` (ID 12590): its copied
> `shmem_aops` initializer previously imported `noop_dirty_folio` through BTF;
> the source unit only compares the table's address. It now loads and passes the
> stock verifier. Five other unresolved BTF cases remain in this candidate.

Recorded command/input/tool observations:

- `p-identity-20261003/full/work/12871/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/p-identity-20261003/full/work/12871/abi.bc -o /workspaces/repository/results/p-identity-20261003/full/objects/12871.o
- `p-identity-20261003/full/work/3551/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/p-identity-20261003/full/work/3551/abi.bc -o /workspaces/repository/results/p-identity-20261003/full/objects/3551.o
- `p-identity-20261003/full/work/6345/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/p-identity-20261003/full/work/6345/abi.bc -o /workspaces/repository/results/p-identity-20261003/full/objects/6345.o
- `p-identity-20261003/full/work/14372/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/p-identity-20261003/full/work/14372/abi.bc -o /workspaces/repository/results/p-identity-20261003/full/objects/14372.o
- `p-identity-20261003/full/work/3162/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/p-identity-20261003/full/work/3162/abi.bc -o /workspaces/repository/results/p-identity-20261003/full/objects/3162.o
- `p-identity-20261003/full/work/11909/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/p-identity-20261003/full/work/11909/abi.bc -o /workspaces/repository/results/p-identity-20261003/full/objects/11909.o
- `p-identity-20261003/full/work/12240/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/p-identity-20261003/full/work/12240/abi.bc -o /workspaces/repository/results/p-identity-20261003/full/objects/12240.o
- `p-identity-20261003/full/work/12813/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/p-identity-20261003/full/work/12813/abi.bc -o /workspaces/repository/results/p-identity-20261003/full/objects/12813.o

Observed results (source statements, including failed attempts):

- `p-identity-20261003/full/work/12871/codegen.log`: LLVM ERROR: Not supported instr: <MCInst 26>
- `p-identity-20261003/full/work/12871/codegen-asm.log`: <inline asm>:1:2: error: invalid register/token name
- `p-identity-20261003/full/work/3551/codegen.log`: LLVM ERROR: Not supported instr: <MCInst 26>
- `p-identity-20261003/full/work/6345/codegen.log`: LLVM ERROR: Not supported instr: <MCInst 26>
- `p-identity-20261003/full/inventory/functions.tsv`: numeric.internal_calls.count=20789
- `p-identity-20261003/full/inventory/functions.tsv`: numeric.donor_calls.count=20789
- `p-identity-20261003/full/inventory/functions.tsv`: numeric.indirect_calls.count=20789
- `p-identity-20261003/full/guests/0/qemu-exit-code.txt`: 0
- `p-identity-20261003/full/guests/1/qemu-exit-code.txt`: 0
- `p-identity-20261003/full/machine-table.tsv`: counts.kind.asm=572
- `p-identity-20261003/full/machine-table.tsv`: counts.kind.intrinsic=2
- `p-identity-20261003/full/machine-table.tsv`: counts.kind.module_asm=384
- `p-identity-20261003/full/machine-table.tsv`: counts.call_kind.call=563
- `p-identity-20261003/full/machine-table.tsv`: counts.call_kind.callbr=11
- `p-identity-20261003/full/machine-table.tsv`: counts.call_kind.module=384

The extract contains 33,979 observation/field/table rows from 118 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 4,206 regular files and read 3,674 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- p-identity-20261003/full/whole-forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-identity-20261003/full/preflight.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-identity-20261003/full/guests/0/guest.log: 4229517 bytes of text not read
- p-identity-20261003/full/guests/1/guest.log: 2041169 bytes of text not read
- p-identity-20261003/full/work/12871/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-identity-20261003/full/work/13153/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-identity-20261003/full/work/14367/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-identity-20261003/full/work/14906/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review

113 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [p-identity-20261003.tar.gz.key-001.csv](p-identity-20261003.tar.gz.key-001.csv), [p-identity-20261003.tar.gz.key-002.csv](p-identity-20261003.tar.gz.key-002.csv), [p-identity-20261003.tar.gz.key-003.csv](p-identity-20261003.tar.gz.key-003.csv), [p-identity-20261003.tar.gz.key-004.csv](p-identity-20261003.tar.gz.key-004.csv).
