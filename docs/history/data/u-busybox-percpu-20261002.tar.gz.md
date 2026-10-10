# u-busybox-percpu-20261002.tar.gz

Recorded 2026-10-10 from `results/u-busybox-percpu-20261002.tar.gz`. Run date 2026-10-02 (name); lane U; stored allocation 167,497,728 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/u-imports/BUSYBOX-PERCPU.md](../../../experiments/u-imports/BUSYBOX-PERCPU.md):

> Raw coverage, BPF objects, and guest loader/verifier logs:
> `results/u-busybox-percpu-20261002/{control,full}/`. The preceding
> same-image set without U machine imports was 101 compiled / 12 admitted;
> the paired control isolates this change from those earlier U mappings.
> Admission is a synthetic-entry load, not live component execution. Arena
> compat isolation is not verification.

Recorded command/input/tool observations:

- `u-busybox-percpu-20261002/full/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Fri Oct  2 19:40:21 UTC 2026
- `u-busybox-percpu-20261002/full/work/14314/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/u-busybox-percpu-20261002/full/work/14314/abi.bc -o /workspaces/repository/results/u-busybox-percpu-20261002/full/objects/14314.o
- `u-busybox-percpu-20261002/full/work/11507/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/u-busybox-percpu-20261002/full/work/11507/abi.bc -o /workspaces/repository/results/u-busybox-percpu-20261002/full/objects/11507.o
- `u-busybox-percpu-20261002/full/work/3404/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/u-busybox-percpu-20261002/full/work/3404/abi.bc -o /workspaces/repository/results/u-busybox-percpu-20261002/full/objects/3404.o
- `u-busybox-percpu-20261002/full/work/13298/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/u-busybox-percpu-20261002/full/work/13298/abi.bc -o /workspaces/repository/results/u-busybox-percpu-20261002/full/objects/13298.o
- `u-busybox-percpu-20261002/full/work/14531/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/u-busybox-percpu-20261002/full/work/14531/abi.bc -o /workspaces/repository/results/u-busybox-percpu-20261002/full/objects/14531.o
- `u-busybox-percpu-20261002/full/work/12130/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/u-busybox-percpu-20261002/full/work/12130/abi.bc -o /workspaces/repository/results/u-busybox-percpu-20261002/full/objects/12130.o
- `u-busybox-percpu-20261002/full/work/12117/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/u-busybox-percpu-20261002/full/work/12117/abi.bc -o /workspaces/repository/results/u-busybox-percpu-20261002/full/objects/12117.o

Observed results (source statements, including failed attempts):

- `u-busybox-percpu-20261002/full/guests/0/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `u-busybox-percpu-20261002/full/guests/0/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `u-busybox-percpu-20261002/full/guests/0/guest.log`: OPEN_FAIL -2
- `u-busybox-percpu-20261002/full/guests/0/guest.log`: PROGRAM f_probe_entry FAIL fd=-2
- `u-busybox-percpu-20261002/full/inventory/functions.tsv`: numeric.internal_calls.count=20774
- `u-busybox-percpu-20261002/full/inventory/functions.tsv`: numeric.donor_calls.count=20774
- `u-busybox-percpu-20261002/full/inventory/functions.tsv`: numeric.indirect_calls.count=20774
- `u-busybox-percpu-20261002/full/guests/0/qemu-exit-code.txt`: 0
- `u-busybox-percpu-20261002/full/guests/0/guest.log`: Command line: console=ttyS0 init=/init panic=-1
- `u-busybox-percpu-20261002/full/guests/0/guest.log`: Kernel command line: console=ttyS0 init=/init panic=-1
- `u-busybox-percpu-20261002/control/machine-table.tsv`: counts.kind.asm=572
- `u-busybox-percpu-20261002/control/machine-table.tsv`: counts.kind.intrinsic=2
- `u-busybox-percpu-20261002/control/machine-table.tsv`: counts.kind.module_asm=384
- `u-busybox-percpu-20261002/control/machine-table.tsv`: counts.call_kind.call=563
- `u-busybox-percpu-20261002/control/machine-table.tsv`: counts.call_kind.callbr=11
- `u-busybox-percpu-20261002/control/machine-table.tsv`: counts.call_kind.module=384

The extract contains 76,420 observation/field/table rows from 76 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 3,709 regular files and read 2,976 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- u-busybox-percpu-20261002/frontier-current/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-busybox-percpu-20261002/frontier-current/executed-frontier.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-busybox-percpu-20261002/full/whole-forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-busybox-percpu-20261002/full/preflight.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-busybox-percpu-20261002/full/work/12130/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-busybox-percpu-20261002/full/work/11923/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-busybox-percpu-20261002/full/work/11647/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-busybox-percpu-20261002/full/work/18204/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review

64 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [u-busybox-percpu-20261002.tar.gz.001.csv](u-busybox-percpu-20261002.tar.gz.001.csv), [u-busybox-percpu-20261002.tar.gz.002.csv](u-busybox-percpu-20261002.tar.gz.002.csv), [u-busybox-percpu-20261002.tar.gz.003.csv](u-busybox-percpu-20261002.tar.gz.003.csv), [u-busybox-percpu-20261002.tar.gz.004.csv](u-busybox-percpu-20261002.tar.gz.004.csv), [u-busybox-percpu-20261002.tar.gz.005.csv](u-busybox-percpu-20261002.tar.gz.005.csv), [u-busybox-percpu-20261002.tar.gz.006.csv](u-busybox-percpu-20261002.tar.gz.006.csv), [u-busybox-percpu-20261002.tar.gz.007.csv](u-busybox-percpu-20261002.tar.gz.007.csv), [u-busybox-percpu-20261002.tar.gz.008.csv](u-busybox-percpu-20261002.tar.gz.008.csv), [u-busybox-percpu-20261002.tar.gz.009.csv](u-busybox-percpu-20261002.tar.gz.009.csv).
