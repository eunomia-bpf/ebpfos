# u-busybox-notrace-20261003.tar.gz

Recorded 2026-10-10 from `results/u-busybox-notrace-20261003.tar.gz`. Run date 2026-10-03 (name); workstream U; stored allocation 59,473,920 bytes.

The existing committed analysis describes the experiment and its inputs:

From [archive/experiments/u-imports/BUSYBOX-NOTRACE-THUNK.md](../../archive/experiments/u-imports/BUSYBOX-NOTRACE-THUNK.md):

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

- `u-busybox-notrace-20261003/target/guests/0/guest.log`: libbpf: object '5818__unit__clo': failed (-22) to create BPF token from '/sys/fs/bpf', skipping optional step...
- `u-busybox-notrace-20261003/target/guests/0/guest.log`: libbpf: Error in probe_ldimm64_full_range_off(): Program unexpectedly failed with message: .
- `u-busybox-notrace-20261003/koperation-ids.tsv`: rows=9
- `u-busybox-notrace-20261003/target/whole-forms.tsv`: rows=52639
- `u-busybox-notrace-20261003/target/whole-forms.tsv`: counts.kind.module_asm=15511
- `u-busybox-notrace-20261003.tar.gz:artifact-counts`: member_bytes=173996149
- `u-busybox-notrace-20261003.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=16
- `u-busybox-notrace-20261003.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=322

The extract contains 52,652 observation/field/table rows from 167 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 4,976 regular files and read 4,568 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [u-busybox-notrace-20261003.tar.gz.001.csv](u-busybox-notrace-20261003.tar.gz.001.csv), [u-busybox-notrace-20261003.tar.gz.002.csv](u-busybox-notrace-20261003.tar.gz.002.csv), [u-busybox-notrace-20261003.tar.gz.003.csv](u-busybox-notrace-20261003.tar.gz.003.csv), [u-busybox-notrace-20261003.tar.gz.004.csv](u-busybox-notrace-20261003.tar.gz.004.csv), [u-busybox-notrace-20261003.tar.gz.005.csv](u-busybox-notrace-20261003.tar.gz.005.csv), [u-busybox-notrace-20261003.tar.gz.006.csv](u-busybox-notrace-20261003.tar.gz.006.csv).
