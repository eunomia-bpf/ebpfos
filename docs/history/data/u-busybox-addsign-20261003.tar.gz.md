# u-busybox-addsign-20261003.tar.gz

Recorded 2026-10-10 from `results/u-busybox-addsign-20261003.tar.gz`. Run date 2026-10-03 (name); lane U; stored allocation 4,632,576 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/u-imports/BUSYBOX-ADD32-SIGN.md](../../../experiments/u-imports/BUSYBOX-ADD32-SIGN.md):

> The four new BPF objects are `atime_needs_update`, `inode_update_time`,
> `current_time`, and `inode_set_ctime_current`. Two fail verifier access checks
> and two stop on unresolved external BTF imports. No verifier admission or
> pipe-write slice function was gained. Raw coverage, compiler failures, and
> guest logs: baseline `results/u-busybox-ptr-xchg-20261003/candidate-full/`,
> candidate `results/u-busybox-addsign-20261003/candidate-full/`.

Recorded command/input/tool observations:

- `u-busybox-addsign-20261003/candidate-full/guests/2/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 09:31:17 UTC 2026
- `u-busybox-addsign-20261003/candidate-full/work/12983/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/u-busybox-addsign-20261003/candidate-full/work/12983/callbacks.bc -o /workspaces/repository/results/u-busybox-addsign-20261003/candidate-full/objects/12983.o
- `u-busybox-addsign-20261003/candidate-full/work/12217/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/u-busybox-addsign-20261003/candidate-full/work/12217/irq.bc -o /workspaces/repository/results/u-busybox-addsign-20261003/candidate-full/objects/12217.o

Observed results (source statements, including failed attempts):

- `u-busybox-addsign-20261003/candidate-full/guests/2/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `u-busybox-addsign-20261003/candidate-full/guests/2/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `u-busybox-addsign-20261003/candidate-full/whole-forms.tsv`: counts.kind.module_asm=15511
- `u-busybox-addsign-20261003/candidate-full/whole-forms.tsv`: counts.kind.asm=32515
- `u-busybox-addsign-20261003/candidate-full/whole-forms.tsv`: counts.kind.intrinsic=4613
- `u-busybox-addsign-20261003/p-table/lowering-table.tsv`: counts.call_kind.call=563
- `u-busybox-addsign-20261003/p-table/lowering-table.tsv`: counts.call_kind.callbr=11
- `u-busybox-addsign-20261003/p-table/lowering-table.tsv`: counts.call_kind.module=384

The extract contains 60,977 observation/field/table rows from 86 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 4,818 regular files and read 4,785 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- u-busybox-addsign-20261003/candidate-full/guests/0/guest.log: 2922263 bytes of text not read
- u-busybox-addsign-20261003/candidate-full/guests/1/guest.log: 2829576 bytes of text not read
- u-busybox-addsign-20261003/candidate-full/work/11949/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-busybox-addsign-20261003/candidate-full/work/4763/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-busybox-addsign-20261003/candidate-full/work/14917/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-busybox-addsign-20261003/candidate-full/work/5477/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-busybox-addsign-20261003/candidate-full/work/13668/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-busybox-addsign-20261003/candidate-full/work/14003/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review

9 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [u-busybox-addsign-20261003.tar.gz.001.csv](u-busybox-addsign-20261003.tar.gz.001.csv), [u-busybox-addsign-20261003.tar.gz.002.csv](u-busybox-addsign-20261003.tar.gz.002.csv), [u-busybox-addsign-20261003.tar.gz.003.csv](u-busybox-addsign-20261003.tar.gz.003.csv), [u-busybox-addsign-20261003.tar.gz.004.csv](u-busybox-addsign-20261003.tar.gz.004.csv), [u-busybox-addsign-20261003.tar.gz.005.csv](u-busybox-addsign-20261003.tar.gz.005.csv), [u-busybox-addsign-20261003.tar.gz.006.csv](u-busybox-addsign-20261003.tar.gz.006.csv), [u-busybox-addsign-20261003.tar.gz.007.csv](u-busybox-addsign-20261003.tar.gz.007.csv).
