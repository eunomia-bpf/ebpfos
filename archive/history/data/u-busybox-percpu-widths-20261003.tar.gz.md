# u-busybox-percpu-widths-20261003.tar.gz

Recorded 2026-10-10 from `results/u-busybox-percpu-widths-20261003.tar.gz`. Run date 2026-10-03 (name); workstream U; stored allocation 48,357,376 bytes.

The existing committed analysis describes the experiment and its inputs:

From [archive/experiments/u-imports/BUSYBOX-PERCPU-WIDTHS.md](../../archive/experiments/u-imports/BUSYBOX-PERCPU-WIDTHS.md):

> Raw coverage, generated form table, compiler logs, and guest logs:
> `results/u-busybox-percpu-widths-20261003/full/`. Intermediate bitcode,
> assembly, and guest initramfs copies were removed. The counts are for
> synthetic-entry load probes, not live BusyBox replacement. Arena compatibility
> provides isolation, not verifier admission.

Recorded command/input/tool observations:

- `u-busybox-percpu-widths-20261003/full/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 09:31:17 UTC 2026
- `u-busybox-percpu-widths-20261003/full/guests/1/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 09:31:17 UTC 2026
- `u-busybox-percpu-widths-20261003/full/work/12983/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/u-busybox-percpu-widths-20261003/full/work/12983/callbacks.bc -o /workspaces/repository/results/u-busybox-percpu-widths-20261003/full/objects/12983.o

Observed results (source statements, including failed attempts):

- `u-busybox-percpu-widths-20261003/full/guests/0/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `u-busybox-percpu-widths-20261003/full/guests/0/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `u-busybox-percpu-widths-20261003/full/whole-forms.tsv`: counts.kind.module_asm=15511
- `u-busybox-percpu-widths-20261003/full/whole-forms.tsv`: counts.kind.asm=32515
- `u-busybox-percpu-widths-20261003/full/whole-forms.tsv`: counts.kind.intrinsic=4613
- `u-busybox-percpu-widths-20261003/full/machine-table.tsv`: counts.call_kind.call=563
- `u-busybox-percpu-widths-20261003/full/machine-table.tsv`: counts.call_kind.callbr=11
- `u-busybox-percpu-widths-20261003/full/machine-table.tsv`: counts.call_kind.module=384

The extract contains 38,023 observation/field/table rows from 165 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 5,054 regular files and read 4,680 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

CSV extracts: [u-busybox-percpu-widths-20261003.tar.gz.001.csv](u-busybox-percpu-widths-20261003.tar.gz.001.csv), [u-busybox-percpu-widths-20261003.tar.gz.002.csv](u-busybox-percpu-widths-20261003.tar.gz.002.csv), [u-busybox-percpu-widths-20261003.tar.gz.003.csv](u-busybox-percpu-widths-20261003.tar.gz.003.csv), [u-busybox-percpu-widths-20261003.tar.gz.004.csv](u-busybox-percpu-widths-20261003.tar.gz.004.csv), [u-busybox-percpu-widths-20261003.tar.gz.005.csv](u-busybox-percpu-widths-20261003.tar.gz.005.csv).
