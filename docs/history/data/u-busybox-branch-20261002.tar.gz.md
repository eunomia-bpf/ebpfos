# u-busybox-branch-20261002.tar.gz

Recorded 2026-10-10 from `results/u-busybox-branch-20261002.tar.gz`. Run date 2026-10-02 (name); lane U; stored allocation 165,421,056 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/u-imports/BUSYBOX-ALTERNATIVE-BRANCH.md](../../../experiments/u-imports/BUSYBOX-ALTERNATIVE-BRANCH.md):

> Raw trace, exact joins, form table, coverage, BPF objects, and guest logs:
> `results/u-busybox-branch-20261002/{trace,control,candidate}/`.

Recorded command/input/tool observations:

- `u-busybox-branch-20261002/candidate/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Fri Oct  2 21:44:32 UTC 2026
- `u-busybox-branch-20261002/candidate/work/11659/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/u-busybox-branch-20261002/candidate/work/11659/abi.bc -o /workspaces/repository/results/u-busybox-branch-20261002/candidate/objects/11659.o
- `u-busybox-branch-20261002/candidate/work/12227/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/u-busybox-branch-20261002/candidate/work/12227/abi.bc -o /workspaces/repository/results/u-busybox-branch-20261002/candidate/objects/12227.o
- `u-busybox-branch-20261002/candidate/work/11525/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/u-busybox-branch-20261002/candidate/work/11525/abi.bc -o /workspaces/repository/results/u-busybox-branch-20261002/candidate/objects/11525.o
- `u-busybox-branch-20261002/candidate/work/11526/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/u-busybox-branch-20261002/candidate/work/11526/abi.bc -o /workspaces/repository/results/u-busybox-branch-20261002/candidate/objects/11526.o
- `u-busybox-branch-20261002/candidate/work/13432/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/u-busybox-branch-20261002/candidate/work/13432/abi.bc -o /workspaces/repository/results/u-busybox-branch-20261002/candidate/objects/13432.o
- `u-busybox-branch-20261002/candidate/work/11501/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/u-busybox-branch-20261002/candidate/work/11501/abi.bc -o /workspaces/repository/results/u-busybox-branch-20261002/candidate/objects/11501.o
- `u-busybox-branch-20261002/candidate/work/14835/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/u-busybox-branch-20261002/candidate/work/14835/abi.bc -o /workspaces/repository/results/u-busybox-branch-20261002/candidate/objects/14835.o

Observed results (source statements, including failed attempts):

- `u-busybox-branch-20261002/trace/console.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `u-busybox-branch-20261002/trace/console.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `u-busybox-branch-20261002/candidate/guests/0/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `u-busybox-branch-20261002/candidate/guests/0/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `u-busybox-branch-20261002/inventory/functions.tsv`: numeric.internal_calls.count=20779
- `u-busybox-branch-20261002/inventory/functions.tsv`: numeric.donor_calls.count=20779
- `u-busybox-branch-20261002/inventory/functions.tsv`: numeric.indirect_calls.count=20779
- `u-busybox-branch-20261002/candidate/inventory/functions.tsv`: numeric.internal_calls.count=20779
- `u-busybox-branch-20261002/control/machine-table.tsv`: counts.kind.asm=572
- `u-busybox-branch-20261002/control/machine-table.tsv`: counts.kind.intrinsic=2
- `u-busybox-branch-20261002/control/machine-table.tsv`: counts.kind.module_asm=384
- `u-busybox-branch-20261002/control/machine-table.tsv`: counts.call_kind.call=563
- `u-busybox-branch-20261002/control/machine-table.tsv`: counts.call_kind.callbr=11
- `u-busybox-branch-20261002/control/machine-table.tsv`: counts.call_kind.module=384

The extract contains 196,518 observation/field/table rows from 86 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 3,635 regular files and read 2,921 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- u-busybox-branch-20261002/whole-forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-busybox-branch-20261002/koperation-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-busybox-branch-20261002/executed.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-busybox-branch-20261002/trace/trace.txt: 13767752 bytes of text not read
- u-busybox-branch-20261002/candidate/whole-forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-busybox-branch-20261002/candidate/preflight.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-busybox-branch-20261002/candidate/work/11659/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-busybox-branch-20261002/candidate/work/18209/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review

72 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [u-busybox-branch-20261002.tar.gz.001.csv](u-busybox-branch-20261002.tar.gz.001.csv), [u-busybox-branch-20261002.tar.gz.002.csv](u-busybox-branch-20261002.tar.gz.002.csv), [u-busybox-branch-20261002.tar.gz.003.csv](u-busybox-branch-20261002.tar.gz.003.csv), [u-busybox-branch-20261002.tar.gz.004.csv](u-busybox-branch-20261002.tar.gz.004.csv), [u-busybox-branch-20261002.tar.gz.005.csv](u-busybox-branch-20261002.tar.gz.005.csv), [u-busybox-branch-20261002.tar.gz.006.csv](u-busybox-branch-20261002.tar.gz.006.csv), [u-busybox-branch-20261002.tar.gz.007.csv](u-busybox-branch-20261002.tar.gz.007.csv), [u-busybox-branch-20261002.tar.gz.008.csv](u-busybox-branch-20261002.tar.gz.008.csv), [u-busybox-branch-20261002.tar.gz.009.csv](u-busybox-branch-20261002.tar.gz.009.csv), [u-busybox-branch-20261002.tar.gz.010.csv](u-busybox-branch-20261002.tar.gz.010.csv), [u-busybox-branch-20261002.tar.gz.011.csv](u-busybox-branch-20261002.tar.gz.011.csv), [u-busybox-branch-20261002.tar.gz.012.csv](u-busybox-branch-20261002.tar.gz.012.csv), [u-busybox-branch-20261002.tar.gz.013.csv](u-busybox-branch-20261002.tar.gz.013.csv), [u-busybox-branch-20261002.tar.gz.014.csv](u-busybox-branch-20261002.tar.gz.014.csv), [u-busybox-branch-20261002.tar.gz.015.csv](u-busybox-branch-20261002.tar.gz.015.csv), [u-busybox-branch-20261002.tar.gz.016.csv](u-busybox-branch-20261002.tar.gz.016.csv), [u-busybox-branch-20261002.tar.gz.017.csv](u-busybox-branch-20261002.tar.gz.017.csv), [u-busybox-branch-20261002.tar.gz.018.csv](u-busybox-branch-20261002.tar.gz.018.csv), [u-busybox-branch-20261002.tar.gz.019.csv](u-busybox-branch-20261002.tar.gz.019.csv), [u-busybox-branch-20261002.tar.gz.020.csv](u-busybox-branch-20261002.tar.gz.020.csv), [u-busybox-branch-20261002.tar.gz.021.csv](u-busybox-branch-20261002.tar.gz.021.csv).
