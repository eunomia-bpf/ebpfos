# u-busybox-preempt-thunk-20261003.tar.gz

Recorded 2026-10-10 from `results/u-busybox-preempt-thunk-20261003.tar.gz`. Run date 2026-10-03 (name); workstream U; stored allocation 19,361,792 bytes.

The existing committed analysis describes the experiment and its inputs:

From [archive/experiments/u-imports/BUSYBOX-HWEIGHT64.md](../../archive/experiments/u-imports/BUSYBOX-HWEIGHT64.md):

> Raw coverage, form table, source snapshots, BPF objects, and guest logs:
> `results/u-busybox-hweight64-20261003/full/`; saved control:
> `results/u-busybox-preempt-thunk-20261003/final/`.

Recorded command/input/tool observations:

- `u-busybox-preempt-thunk-20261003/final/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Fri Oct  2 19:40:21 UTC 2026
- `u-busybox-preempt-thunk-20261003/final/guests/1/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Fri Oct  2 19:40:21 UTC 2026
- `u-busybox-preempt-thunk-20261003/final/work/3551/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/u-busybox-preempt-thunk-20261003/final/work/3551/abi.bc -o /workspaces/repository/results/u-busybox-preempt-thunk-20261003/final/objects/3551.o

Observed results (source statements, including failed attempts):

- `u-busybox-preempt-thunk-20261003/final/guests/0/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `u-busybox-preempt-thunk-20261003/final/guests/0/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `u-busybox-preempt-thunk-20261003/final/whole-forms.tsv`: counts.kind.module_asm=15375
- `u-busybox-preempt-thunk-20261003/final/whole-forms.tsv`: counts.kind.asm=32451
- `u-busybox-preempt-thunk-20261003/final/whole-forms.tsv`: counts.kind.intrinsic=4603
- `u-busybox-preempt-thunk-20261003/final/machine-table.tsv`: counts.call_kind.call=563
- `u-busybox-preempt-thunk-20261003/final/machine-table.tsv`: counts.call_kind.callbr=11
- `u-busybox-preempt-thunk-20261003/final/machine-table.tsv`: counts.call_kind.module=384

The extract contains 17,014 observation/field/table rows from 60 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 2,360 regular files and read 2,196 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

CSV extracts: [u-busybox-preempt-thunk-20261003.tar.gz.001.csv](u-busybox-preempt-thunk-20261003.tar.gz.001.csv), [u-busybox-preempt-thunk-20261003.tar.gz.002.csv](u-busybox-preempt-thunk-20261003.tar.gz.002.csv).
