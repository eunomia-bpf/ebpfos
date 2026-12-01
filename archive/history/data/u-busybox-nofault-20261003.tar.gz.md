# u-busybox-nofault-20261003.tar.gz

Recorded 2026-10-10 from `results/u-busybox-nofault-20261003.tar.gz`. Run date 2026-10-03 (name); workstream U; stored allocation 55,480,320 bytes.

The existing committed analysis describes the experiment and its inputs:

From [archive/experiments/u-imports/BUSYBOX-KERNEL-NOFAULT-READ.md](../../archive/experiments/u-imports/BUSYBOX-KERNEL-NOFAULT-READ.md):

> `copy_from_kernel_nofault` is the sole new compiled and admitted root; no
> previous pass was lost. Five selected roots clear preflight. `prepend_name`
> and `prepend` next fail at builtin memcpy; `d_path` and `prepend_path` next
> fail at other inline assembly. The pipe-write slice remains 4/16 compiled
> and 1/16 admitted. Raw coverage, generated table, compiler logs, and full
> guest logs: `results/u-busybox-nofault-20261003/full/`; focused guest:
> `results/u-busybox-nofault-20261003/target/`. Intermediate bitcode, assembly,
> and guest initramfs copies were deleted after verification.

Recorded command/input/tool observations:

- `u-busybox-nofault-20261003/target/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 09:31:17 UTC 2026
- `u-busybox-nofault-20261003/target/work/10888/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/u-busybox-nofault-20261003/target/work/10888/irq.bc -o /workspaces/repository/results/u-busybox-nofault-20261003/target/objects/10888.o
- `u-busybox-nofault-20261003/full/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 09:31:17 UTC 2026

Observed results (source statements, including failed attempts):

- `u-busybox-nofault-20261003/target/guests/0/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `u-busybox-nofault-20261003/target/guests/0/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `u-busybox-nofault-20261003/target/whole-forms.tsv`: counts.kind.module_asm=15511
- `u-busybox-nofault-20261003/target/whole-forms.tsv`: counts.kind.asm=32515
- `u-busybox-nofault-20261003/target/whole-forms.tsv`: counts.kind.intrinsic=4613
- `u-busybox-nofault-20261003/machine-table.tsv`: counts.call_kind.call=563
- `u-busybox-nofault-20261003/machine-table.tsv`: counts.call_kind.callbr=11
- `u-busybox-nofault-20261003/machine-table.tsv`: counts.call_kind.module=384

The extract contains 63,535 observation/field/table rows from 169 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 5,050 regular files and read 4,640 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

CSV extracts: [u-busybox-nofault-20261003.tar.gz.001.csv](u-busybox-nofault-20261003.tar.gz.001.csv), [u-busybox-nofault-20261003.tar.gz.002.csv](u-busybox-nofault-20261003.tar.gz.002.csv), [u-busybox-nofault-20261003.tar.gz.003.csv](u-busybox-nofault-20261003.tar.gz.003.csv), [u-busybox-nofault-20261003.tar.gz.004.csv](u-busybox-nofault-20261003.tar.gz.004.csv), [u-busybox-nofault-20261003.tar.gz.005.csv](u-busybox-nofault-20261003.tar.gz.005.csv), [u-busybox-nofault-20261003.tar.gz.006.csv](u-busybox-nofault-20261003.tar.gz.006.csv), [u-busybox-nofault-20261003.tar.gz.007.csv](u-busybox-nofault-20261003.tar.gz.007.csv).
