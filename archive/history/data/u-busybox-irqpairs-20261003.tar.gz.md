# u-busybox-irqpairs-20261003.tar.gz

Recorded 2026-10-10 from `results/u-busybox-irqpairs-20261003.tar.gz`. Run date 2026-10-03 (name); workstream U; stored allocation 44,924,928 bytes.

The existing committed analysis describes the experiment and its inputs:

From [archive/experiments/u-imports/BUSYBOX-IRQ-PAIRS.md](../../archive/experiments/u-imports/BUSYBOX-IRQ-PAIRS.md):

> Raw results: `results/u-busybox-irqpairs-20261003/full/` (coverage and both
> guest logs), `new-admission/` (focused load), `noop-control/` (causal object),
> and `probe-guest/` (paired kfunc load). Large intermediate assembly and guest
> initramfs copies were removed. These are synthetic-entry load admissions,
> not live replacement of BusyBox calls. Arena compat isolation is not
> verification.

Recorded command/input/tool observations:

- `u-busybox-irqpairs-20261003/new-admission/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 09:31:17 UTC 2026
- `u-busybox-irqpairs-20261003/new-admission/work/6373/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/u-busybox-irqpairs-20261003/new-admission/work/6373/callbacks.bc -o /workspaces/repository/results/u-busybox-irqpairs-20261003/new-admission/objects/6373.o
- `u-busybox-irqpairs-20261003/full/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 09:31:17 UTC 2026

Observed results (source statements, including failed attempts):

- `u-busybox-irqpairs-20261003/new-admission/guests/0/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `u-busybox-irqpairs-20261003/new-admission/guests/0/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `u-busybox-irqpairs-20261003/new-admission/whole-forms.tsv`: counts.kind.module_asm=15511
- `u-busybox-irqpairs-20261003/new-admission/whole-forms.tsv`: counts.kind.asm=32515
- `u-busybox-irqpairs-20261003/new-admission/whole-forms.tsv`: counts.kind.intrinsic=4613
- `u-busybox-irqpairs-20261003/noop-control/machine-table.tsv`: counts.call_kind.call=563
- `u-busybox-irqpairs-20261003/noop-control/machine-table.tsv`: counts.call_kind.callbr=11
- `u-busybox-irqpairs-20261003/noop-control/machine-table.tsv`: counts.call_kind.module=384

The extract contains 63,889 observation/field/table rows from 173 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 4,882 regular files and read 4,613 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

CSV extracts: [u-busybox-irqpairs-20261003.tar.gz.001.csv](u-busybox-irqpairs-20261003.tar.gz.001.csv), [u-busybox-irqpairs-20261003.tar.gz.002.csv](u-busybox-irqpairs-20261003.tar.gz.002.csv), [u-busybox-irqpairs-20261003.tar.gz.003.csv](u-busybox-irqpairs-20261003.tar.gz.003.csv), [u-busybox-irqpairs-20261003.tar.gz.004.csv](u-busybox-irqpairs-20261003.tar.gz.004.csv), [u-busybox-irqpairs-20261003.tar.gz.005.csv](u-busybox-irqpairs-20261003.tar.gz.005.csv), [u-busybox-irqpairs-20261003.tar.gz.006.csv](u-busybox-irqpairs-20261003.tar.gz.006.csv), [u-busybox-irqpairs-20261003.tar.gz.007.csv](u-busybox-irqpairs-20261003.tar.gz.007.csv).
