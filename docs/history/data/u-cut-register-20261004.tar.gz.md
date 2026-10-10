# u-cut-register-20261004.tar.gz

Recorded 2026-10-10 from `results/u-cut-register-20261004.tar.gz`. Run date 2026-10-04 (name); lane U; stored allocation 13,389,824 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-u-imports-rounds.md](../../../docs/history/2026-10-10-u-imports-rounds.md):

> The committed current-branch 17-entry set uses
> `rcu_is_cpu_rrupt_from_idle` instead of `wait_for_random_bytes` in its
> last slot; its focused guest admits
> both new calls and existing `send_ipi` controls. Loading the same two
> objects without the component
> flag makes the stock verifier reject the imports as not allowed. Raw
> output: `results/u-cut-register-20261004/` (`guest-scalar-probe`,
> `guest-scalar-denied`, `bounded-final-focused`, `baseline-full`,
> `registered-full`, `current-final-full`, `final-cut-full`,
> `f696-focused-18`, `f696-full`, `f696-provider-full`).
> The two latter full directories each have nine pinned-source guest batches with
> begin/end markers and per-case load results. The guest exit device reports
> `ioperm` unavailable, so the driver exits nonzero after the final marker;
> admission counts come from per-case `LOAD_RESULT 0` and a successful case
> return, which also covers console-interrupted `PASS` lines.

Recorded command/input/tool observations:

- `u-cut-register-20261004/current-final-full/guest-6/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #5 SMP PREEMPT Sun Oct  4 08:55:19 UTC 2026
- `u-cut-register-20261004/current-final-full/guest-5/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #5 SMP PREEMPT Sun Oct  4 08:55:19 UTC 2026
- `u-cut-register-20261004/current-final-full/guest-3/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #5 SMP PREEMPT Sun Oct  4 08:55:19 UTC 2026

Observed results (source statements, including failed attempts):

- `u-cut-register-20261004/current-final-full/guest-6/guest.log`: libbpf: object '13062__unit__cl': failed (-22) to create BPF token from '/sys/fs/bpf', skipping optional step...
- `u-cut-register-20261004/current-final-full/guest-6/guest.log`: libbpf: Error in probe_ldimm64_full_range_off(): Program unexpectedly failed with message: .
- `u-cut-register-20261004/current-final-full/guest-6/qemu-exit-code.txt`: 0
- `u-cut-register-20261004/current-final-full/guest-6/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `u-cut-register-20261004/current-final-full/guest-6/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `u-cut-register-20261004/baseline-kernel-build.log`: Kernel: arch/x86/boot/bzImage is ready  (#2)
- `u-cut-register-20261004.tar.gz:artifact-counts`: regular_files=440
- `u-cut-register-20261004.tar.gz:artifact-counts`: member_bytes=86135256

The extract contains 78,045 observation/field/table rows from 71 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 440 regular files and read 379 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- u-cut-register-20261004/denied-ir-attrs.tsv: 221 rows disagree with the table header

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [u-cut-register-20261004.tar.gz.001.csv](u-cut-register-20261004.tar.gz.001.csv), [u-cut-register-20261004.tar.gz.002.csv](u-cut-register-20261004.tar.gz.002.csv), [u-cut-register-20261004.tar.gz.003.csv](u-cut-register-20261004.tar.gz.003.csv), [u-cut-register-20261004.tar.gz.004.csv](u-cut-register-20261004.tar.gz.004.csv), [u-cut-register-20261004.tar.gz.005.csv](u-cut-register-20261004.tar.gz.005.csv), [u-cut-register-20261004.tar.gz.006.csv](u-cut-register-20261004.tar.gz.006.csv), [u-cut-register-20261004.tar.gz.007.csv](u-cut-register-20261004.tar.gz.007.csv), [u-cut-register-20261004.tar.gz.008.csv](u-cut-register-20261004.tar.gz.008.csv), [u-cut-register-20261004.tar.gz.009.csv](u-cut-register-20261004.tar.gz.009.csv).
