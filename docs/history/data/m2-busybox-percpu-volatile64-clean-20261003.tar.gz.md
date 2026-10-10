# m2-busybox-percpu-volatile64-clean-20261003.tar.gz

Recorded 2026-10-10 from `results/m2-busybox-percpu-volatile64-clean-20261003.tar.gz`. Run date 2026-10-03 (name); lane M2; stored allocation 32,960,512 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/m2-busybox-set/percpu-volatile64-round.md](../../../experiments/m2-busybox-set/percpu-volatile64-round.md):

> Raw source snapshots, coverage, objects, and guest logs:
> `results/m2-busybox-percpu-volatile64-clean-20261003/{control,candidate}/`.

Recorded command/input/tool observations:

- `m2-busybox-percpu-volatile64-clean-20261003/candidate/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Fri Oct  2 19:40:21 UTC 2026
- `m2-busybox-percpu-volatile64-clean-20261003/candidate/guests/1/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Fri Oct  2 19:40:21 UTC 2026
- `m2-busybox-percpu-volatile64-clean-20261003/candidate/work/12498/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m2-busybox-percpu-volatile64-clean-20261003/candidate/work/12498/abi.bc -o /workspaces/repository/results/m2-busybox-percpu-volatile64-clean-20261003/candidate/objects/12498.o
- `m2-busybox-percpu-volatile64-clean-20261003/candidate/work/4304/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m2-busybox-percpu-volatile64-clean-20261003/candidate/work/4304/callbacks.bc -o /workspaces/repository/results/m2-busybox-percpu-volatile64-clean-20261003/candidate/objects/4304.o
- `m2-busybox-percpu-volatile64-clean-20261003/candidate/work/4304/codegen-asm.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=asm /workspaces/repository/results/m2-busybox-percpu-volatile64-clean-20261003/candidate/work/4304/callbacks.bc -o /workspaces/repository/results/m2-busybox-percpu-volatile64-clean-20261003/candidate/work/4304/codegen.s
- `m2-busybox-percpu-volatile64-clean-20261003/candidate/work/4745/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m2-busybox-percpu-volatile64-clean-20261003/candidate/work/4745/abi.bc -o /workspaces/repository/results/m2-busybox-percpu-volatile64-clean-20261003/candidate/objects/4745.o
- `m2-busybox-percpu-volatile64-clean-20261003/candidate/work/4745/codegen-asm.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=asm /workspaces/repository/results/m2-busybox-percpu-volatile64-clean-20261003/candidate/work/4745/abi.bc -o /workspaces/repository/results/m2-busybox-percpu-volatile64-clean-20261003/candidate/work/4745/codegen.s
- `m2-busybox-percpu-volatile64-clean-20261003/candidate/work/11921/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m2-busybox-percpu-volatile64-clean-20261003/candidate/work/11921/abi.bc -o /workspaces/repository/results/m2-busybox-percpu-volatile64-clean-20261003/candidate/objects/11921.o

Observed results (source statements, including failed attempts):

- `m2-busybox-percpu-volatile64-clean-20261003/candidate/guests/0/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `m2-busybox-percpu-volatile64-clean-20261003/candidate/guests/0/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `m2-busybox-percpu-volatile64-clean-20261003/candidate/guests/0/guest.log`: OPEN_FAIL -2
- `m2-busybox-percpu-volatile64-clean-20261003/candidate/guests/0/guest.log`: PROGRAM f_probe_entry FAIL fd=-2
- `m2-busybox-percpu-volatile64-clean-20261003/candidate/inventory/functions.tsv`: numeric.internal_calls.count=20774
- `m2-busybox-percpu-volatile64-clean-20261003/candidate/inventory/functions.tsv`: numeric.donor_calls.count=20774
- `m2-busybox-percpu-volatile64-clean-20261003/candidate/inventory/functions.tsv`: numeric.indirect_calls.count=20774
- `m2-busybox-percpu-volatile64-clean-20261003/candidate/guests/0/qemu-exit-code.txt`: 0
- `m2-busybox-percpu-volatile64-clean-20261003/candidate/guests/0/guest.log`: Command line: console=ttyS0 init=/init panic=-1
- `m2-busybox-percpu-volatile64-clean-20261003/candidate/guests/0/guest.log`: Kernel command line: console=ttyS0 init=/init panic=-1
- `m2-busybox-percpu-volatile64-clean-20261003/control/machine-table.tsv`: counts.kind.asm=572
- `m2-busybox-percpu-volatile64-clean-20261003/control/machine-table.tsv`: counts.kind.intrinsic=2
- `m2-busybox-percpu-volatile64-clean-20261003/control/machine-table.tsv`: counts.kind.module_asm=384
- `m2-busybox-percpu-volatile64-clean-20261003/control/machine-table.tsv`: counts.call_kind.call=563
- `m2-busybox-percpu-volatile64-clean-20261003/control/machine-table.tsv`: counts.call_kind.callbr=11
- `m2-busybox-percpu-volatile64-clean-20261003/control/machine-table.tsv`: counts.call_kind.module=384

The extract contains 99,016 observation/field/table rows from 24 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 498 regular files and read 208 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- m2-busybox-percpu-volatile64-clean-20261003/candidate/preflight.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-busybox-percpu-volatile64-clean-20261003/candidate/work/12498/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-busybox-percpu-volatile64-clean-20261003/candidate/work/4304/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-busybox-percpu-volatile64-clean-20261003/candidate/work/4745/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-busybox-percpu-volatile64-clean-20261003/candidate/patterns.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-busybox-percpu-volatile64-clean-20261003/control/preflight.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-busybox-percpu-volatile64-clean-20261003/control/work/12498/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-busybox-percpu-volatile64-clean-20261003/control/work/4304/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review

10 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [m2-busybox-percpu-volatile64-clean-20261003.tar.gz.001.csv](m2-busybox-percpu-volatile64-clean-20261003.tar.gz.001.csv), [m2-busybox-percpu-volatile64-clean-20261003.tar.gz.002.csv](m2-busybox-percpu-volatile64-clean-20261003.tar.gz.002.csv), [m2-busybox-percpu-volatile64-clean-20261003.tar.gz.003.csv](m2-busybox-percpu-volatile64-clean-20261003.tar.gz.003.csv), [m2-busybox-percpu-volatile64-clean-20261003.tar.gz.004.csv](m2-busybox-percpu-volatile64-clean-20261003.tar.gz.004.csv), [m2-busybox-percpu-volatile64-clean-20261003.tar.gz.005.csv](m2-busybox-percpu-volatile64-clean-20261003.tar.gz.005.csv), [m2-busybox-percpu-volatile64-clean-20261003.tar.gz.006.csv](m2-busybox-percpu-volatile64-clean-20261003.tar.gz.006.csv), [m2-busybox-percpu-volatile64-clean-20261003.tar.gz.007.csv](m2-busybox-percpu-volatile64-clean-20261003.tar.gz.007.csv), [m2-busybox-percpu-volatile64-clean-20261003.tar.gz.008.csv](m2-busybox-percpu-volatile64-clean-20261003.tar.gz.008.csv), [m2-busybox-percpu-volatile64-clean-20261003.tar.gz.009.csv](m2-busybox-percpu-volatile64-clean-20261003.tar.gz.009.csv), [m2-busybox-percpu-volatile64-clean-20261003.tar.gz.010.csv](m2-busybox-percpu-volatile64-clean-20261003.tar.gz.010.csv), [m2-busybox-percpu-volatile64-clean-20261003.tar.gz.011.csv](m2-busybox-percpu-volatile64-clean-20261003.tar.gz.011.csv), [m2-busybox-percpu-volatile64-clean-20261003.tar.gz.012.csv](m2-busybox-percpu-volatile64-clean-20261003.tar.gz.012.csv), [m2-busybox-percpu-volatile64-clean-20261003.tar.gz.013.csv](m2-busybox-percpu-volatile64-clean-20261003.tar.gz.013.csv).
