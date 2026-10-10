# m2-busybox-postdom-20261003.tar.gz

Recorded 2026-10-10 from `results/m2-busybox-postdom-20261003.tar.gz`. Run date 2026-10-03 (name); lane M2; stored allocation 64,987,136 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/m2-busybox-set/postdom-root-round.md](../../../experiments/m2-busybox-set/postdom-root-round.md):

> Raw control: `results/m2-busybox-root-20261003/full/`. Raw candidate and
> focused run: `results/m2-busybox-postdom-20261003/{full,invalid55}/`.
> The map values are diagnostic compat state, not native Linux objects.
> These admissions are not composed BusyBox execution or live replacement;
> arena isolation is not verification.

From [experiments/m2-busybox-set/prune-round.md](../../../experiments/m2-busybox-set/prune-round.md):

> Raw control: `results/m2-busybox-postdom-20261003/full/`. Raw candidate and
> focused run: `results/m2-busybox-prune-20261003/{full,btf35}/`.
> These are synthetic map-backed load probes, not composed BusyBox execution
> or live replacement. Arena isolation is not verification.

Recorded command/input/tool observations:

- `m2-busybox-postdom-20261003/invalid55/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Fri Oct  2 19:40:21 UTC 2026
- `m2-busybox-postdom-20261003/invalid55/work/6345/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m2-busybox-postdom-20261003/invalid55/work/6345/abi.bc -o /workspaces/repository/results/m2-busybox-postdom-20261003/invalid55/objects/6345.o
- `m2-busybox-postdom-20261003/invalid55/work/3404/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m2-busybox-postdom-20261003/invalid55/work/3404/abi.bc -o /workspaces/repository/results/m2-busybox-postdom-20261003/invalid55/objects/3404.o
- `m2-busybox-postdom-20261003/invalid55/work/14531/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m2-busybox-postdom-20261003/invalid55/work/14531/abi.bc -o /workspaces/repository/results/m2-busybox-postdom-20261003/invalid55/objects/14531.o
- `m2-busybox-postdom-20261003/invalid55/work/12117/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m2-busybox-postdom-20261003/invalid55/work/12117/abi.bc -o /workspaces/repository/results/m2-busybox-postdom-20261003/invalid55/objects/12117.o
- `m2-busybox-postdom-20261003/invalid55/work/13449/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m2-busybox-postdom-20261003/invalid55/work/13449/abi.bc -o /workspaces/repository/results/m2-busybox-postdom-20261003/invalid55/objects/13449.o
- `m2-busybox-postdom-20261003/invalid55/work/11655/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m2-busybox-postdom-20261003/invalid55/work/11655/abi.bc -o /workspaces/repository/results/m2-busybox-postdom-20261003/invalid55/objects/11655.o
- `m2-busybox-postdom-20261003/invalid55/work/11647/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m2-busybox-postdom-20261003/invalid55/work/11647/callbacks.bc -o /workspaces/repository/results/m2-busybox-postdom-20261003/invalid55/objects/11647.o

Observed results (source statements, including failed attempts):

- `m2-busybox-postdom-20261003/invalid55/guests/0/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `m2-busybox-postdom-20261003/invalid55/guests/0/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `m2-busybox-postdom-20261003/invalid55/guests/0/guest.log`: PROGRAM f_probe_entry FAIL fd=-2
- `m2-busybox-postdom-20261003/invalid55/guests/0/guest.log`: libbpf: BTF loading error: -22
- `m2-busybox-postdom-20261003/invalid55/inventory/functions.tsv`: numeric.internal_calls.count=20774
- `m2-busybox-postdom-20261003/invalid55/inventory/functions.tsv`: numeric.donor_calls.count=20774
- `m2-busybox-postdom-20261003/invalid55/inventory/functions.tsv`: numeric.indirect_calls.count=20774
- `m2-busybox-postdom-20261003/invalid55/guests/0/qemu-exit-code.txt`: 0
- `m2-busybox-postdom-20261003/invalid55/guests/0/guest.log`: Command line: console=ttyS0 init=/init panic=-1
- `m2-busybox-postdom-20261003/invalid55/guests/0/guest.log`: Kernel command line: console=ttyS0 init=/init panic=-1
- `m2-busybox-postdom-20261003/full/machine-table.tsv`: counts.kind.asm=572
- `m2-busybox-postdom-20261003/full/machine-table.tsv`: counts.kind.intrinsic=2
- `m2-busybox-postdom-20261003/full/machine-table.tsv`: counts.kind.module_asm=384
- `m2-busybox-postdom-20261003/full/machine-table.tsv`: counts.call_kind.call=563
- `m2-busybox-postdom-20261003/full/machine-table.tsv`: counts.call_kind.callbr=11
- `m2-busybox-postdom-20261003/full/machine-table.tsv`: counts.call_kind.module=384

The extract contains 124,986 observation/field/table rows from 76 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 4,144 regular files and read 3,630 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- m2-busybox-postdom-20261003/invalid55/whole-forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-busybox-postdom-20261003/invalid55/preflight.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-busybox-postdom-20261003/invalid55/patterns.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-busybox-postdom-20261003/full/whole-forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-busybox-postdom-20261003/full/preflight.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-busybox-postdom-20261003/full/work/12813/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-busybox-postdom-20261003/full/work/12456/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-busybox-postdom-20261003/full/work/13260/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review

63 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [m2-busybox-postdom-20261003.tar.gz.001.csv](m2-busybox-postdom-20261003.tar.gz.001.csv), [m2-busybox-postdom-20261003.tar.gz.002.csv](m2-busybox-postdom-20261003.tar.gz.002.csv), [m2-busybox-postdom-20261003.tar.gz.003.csv](m2-busybox-postdom-20261003.tar.gz.003.csv), [m2-busybox-postdom-20261003.tar.gz.004.csv](m2-busybox-postdom-20261003.tar.gz.004.csv), [m2-busybox-postdom-20261003.tar.gz.005.csv](m2-busybox-postdom-20261003.tar.gz.005.csv), [m2-busybox-postdom-20261003.tar.gz.006.csv](m2-busybox-postdom-20261003.tar.gz.006.csv), [m2-busybox-postdom-20261003.tar.gz.007.csv](m2-busybox-postdom-20261003.tar.gz.007.csv), [m2-busybox-postdom-20261003.tar.gz.008.csv](m2-busybox-postdom-20261003.tar.gz.008.csv), [m2-busybox-postdom-20261003.tar.gz.009.csv](m2-busybox-postdom-20261003.tar.gz.009.csv), [m2-busybox-postdom-20261003.tar.gz.010.csv](m2-busybox-postdom-20261003.tar.gz.010.csv), [m2-busybox-postdom-20261003.tar.gz.011.csv](m2-busybox-postdom-20261003.tar.gz.011.csv), [m2-busybox-postdom-20261003.tar.gz.012.csv](m2-busybox-postdom-20261003.tar.gz.012.csv), [m2-busybox-postdom-20261003.tar.gz.013.csv](m2-busybox-postdom-20261003.tar.gz.013.csv), [m2-busybox-postdom-20261003.tar.gz.014.csv](m2-busybox-postdom-20261003.tar.gz.014.csv).
