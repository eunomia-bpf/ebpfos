# u-busybox-notrace-20261003.tar.gz

Recorded 2026-10-10 from `results/u-busybox-notrace-20261003.tar.gz`. Run date 2026-10-03 (name); lane U; stored allocation 59,473,920 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/u-imports/BUSYBOX-NOTRACE-THUNK.md](../../../experiments/u-imports/BUSYBOX-NOTRACE-THUNK.md):

> The focused `rcu_is_watching` closure advanced from preflight failure to a
> BPF object admitted by the stock verifier in a real four-vCPU KVM guest
> (`results/u-busybox-notrace-20261003/target/`). This function is **not** one
> of the 993 selected BusyBox-executed roots, so this admission is not a set
> count increase.

Recorded command/input/tool observations:

- `u-busybox-notrace-20261003/target/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 09:31:17 UTC 2026
- `u-busybox-notrace-20261003/full/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 09:31:17 UTC 2026
- `u-busybox-notrace-20261003/full/guests/1/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 09:31:17 UTC 2026

Observed results (source statements, including failed attempts):

- `u-busybox-notrace-20261003/target/guests/0/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `u-busybox-notrace-20261003/target/guests/0/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `u-busybox-notrace-20261003/target/whole-forms.tsv`: counts.kind.module_asm=15511
- `u-busybox-notrace-20261003/target/whole-forms.tsv`: counts.kind.asm=32515
- `u-busybox-notrace-20261003/target/whole-forms.tsv`: counts.kind.intrinsic=4613
- `u-busybox-notrace-20261003/full/machine-table.tsv`: counts.call_kind.call=563
- `u-busybox-notrace-20261003/full/machine-table.tsv`: counts.call_kind.callbr=11
- `u-busybox-notrace-20261003/full/machine-table.tsv`: counts.call_kind.module=384

The extract contains 50,792 observation/field/table rows from 166 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 4,976 regular files and read 4,567 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- u-busybox-notrace-20261003/koperation-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [u-busybox-notrace-20261003.tar.gz.001.csv](u-busybox-notrace-20261003.tar.gz.001.csv), [u-busybox-notrace-20261003.tar.gz.002.csv](u-busybox-notrace-20261003.tar.gz.002.csv), [u-busybox-notrace-20261003.tar.gz.003.csv](u-busybox-notrace-20261003.tar.gz.003.csv), [u-busybox-notrace-20261003.tar.gz.004.csv](u-busybox-notrace-20261003.tar.gz.004.csv), [u-busybox-notrace-20261003.tar.gz.005.csv](u-busybox-notrace-20261003.tar.gz.005.csv), [u-busybox-notrace-20261003.tar.gz.006.csv](u-busybox-notrace-20261003.tar.gz.006.csv).
