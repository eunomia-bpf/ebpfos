# u-busybox-dead-code-20261003.tar.gz

Recorded 2026-10-10 from `results/u-busybox-dead-code-20261003.tar.gz`. Run date 2026-10-03 (name); lane U; stored allocation 42,704,896 bytes.

The existing committed analysis describes the experiment and its inputs:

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

- `u-busybox-dead-code-20261003/full/work/12871/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/u-busybox-dead-code-20261003/full/work/12871/abi.bc -o /workspaces/repository/results/u-busybox-dead-code-20261003/full/objects/12871.o
- `u-busybox-dead-code-20261003/full/work/3551/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/u-busybox-dead-code-20261003/full/work/3551/abi.bc -o /workspaces/repository/results/u-busybox-dead-code-20261003/full/objects/3551.o
- `u-busybox-dead-code-20261003/full/work/6345/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/u-busybox-dead-code-20261003/full/work/6345/abi.bc -o /workspaces/repository/results/u-busybox-dead-code-20261003/full/objects/6345.o

Observed results (source statements, including failed attempts):

- `u-busybox-dead-code-20261003/full/work/12871/codegen.log`: <inline asm>:1:2: error: invalid register/token name
- `u-busybox-dead-code-20261003/full/work/12871/codegen.log`: LLVM ERROR: Not supported instr: <MCInst 26>
- `u-busybox-dead-code-20261003/full/whole-forms.tsv`: counts.kind.module_asm=15472
- `u-busybox-dead-code-20261003/full/whole-forms.tsv`: counts.kind.asm=32504
- `u-busybox-dead-code-20261003/full/whole-forms.tsv`: counts.kind.intrinsic=4611
- `u-busybox-dead-code-20261003/control/machine-table.tsv`: counts.call_kind.call=563
- `u-busybox-dead-code-20261003/control/machine-table.tsv`: counts.call_kind.callbr=11
- `u-busybox-dead-code-20261003/control/machine-table.tsv`: counts.call_kind.module=384

The extract contains 69,861 observation/field/table rows from 236 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 7,704 regular files and read 7,348 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- u-busybox-dead-code-20261003/full/guests/0/guest.log: 4265359 bytes of text not read
- u-busybox-dead-code-20261003/full/guests/1/guest.log: 2021248 bytes of text not read
- u-busybox-dead-code-20261003/full/work/14906/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-busybox-dead-code-20261003/full/work/11938/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-busybox-dead-code-20261003/full/work/4763/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-busybox-dead-code-20261003/full/work/5477/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-busybox-dead-code-20261003/full/work/13657/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-busybox-dead-code-20261003/full/work/13992/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review

18 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [u-busybox-dead-code-20261003.tar.gz.001.csv](u-busybox-dead-code-20261003.tar.gz.001.csv), [u-busybox-dead-code-20261003.tar.gz.002.csv](u-busybox-dead-code-20261003.tar.gz.002.csv), [u-busybox-dead-code-20261003.tar.gz.003.csv](u-busybox-dead-code-20261003.tar.gz.003.csv), [u-busybox-dead-code-20261003.tar.gz.004.csv](u-busybox-dead-code-20261003.tar.gz.004.csv), [u-busybox-dead-code-20261003.tar.gz.005.csv](u-busybox-dead-code-20261003.tar.gz.005.csv), [u-busybox-dead-code-20261003.tar.gz.006.csv](u-busybox-dead-code-20261003.tar.gz.006.csv), [u-busybox-dead-code-20261003.tar.gz.007.csv](u-busybox-dead-code-20261003.tar.gz.007.csv), [u-busybox-dead-code-20261003.tar.gz.008.csv](u-busybox-dead-code-20261003.tar.gz.008.csv).
