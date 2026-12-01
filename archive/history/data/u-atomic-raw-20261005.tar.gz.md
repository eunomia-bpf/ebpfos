# u-atomic-raw-20261005.tar.gz

Recorded 2026-10-10 from `results/u-atomic-raw-20261005.tar.gz`. Run date 2026-10-05 (name); workstream U; stored allocation 13,475,840 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-u-imports-rounds.md](../../../docs/history/2026-10-10-u-imports-rounds.md):

> Raw evidence: `results/m2-unified-typed-measurement-20261005/stock-loads.tsv`
> (before); `results/u-atomic-raw-20261005/kernel-build.log`,
> `guest-typed-flags.log`, `qemu-typed-flags-exit-code.txt`,
> `kernel-image.sha256`, and the saved diagnostic loader source (after).
> An initial guest run with the prior M2 loader reached the current kernel's
> program-flag check with raw tracepoints marked sleepable and returned `EINVAL`
> before verifier logging; `guest.log` records that harness failure.

Recorded command/input/tool observations:

- `u-atomic-raw-20261005/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #11 SMP PREEMPT Mon Oct  5 06:33:17 UTC 2026
- `u-atomic-raw-20261005/guest-typed-flags.log`: Booting from ROM...Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #11 SMP PREEMPT Mon Oct  5 06:33:17 UTC 2026

Observed results (source statements, including failed attempts):

- `u-atomic-raw-20261005/guest.log`: libbpf: prog 'ebpfos_function_entry': BPF program load failed: -EINVAL
- `u-atomic-raw-20261005/guest.log`: libbpf: prog 'ebpfos_function_entry': failed to load: -EINVAL
- `u-atomic-raw-20261005/qemu-exit-code.txt`: 0
- `u-atomic-raw-20261005/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `u-atomic-raw-20261005/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `u-atomic-raw-20261005/guest-typed-flags.log`: processed 10 insns (limit 1000000) max_states_per_insn 0 total_states 0 peak_states 0 mark_read 0
- `u-atomic-raw-20261005/guest-typed-flags.log`: libbpf: failed to load object '/objects/10733.o'
- `u-atomic-raw-20261005/guest-typed-flags.log`: processed 14 insns (limit 1000000) max_states_per_insn 0 total_states 1 peak_states 1 mark_read 0

The extract contains 83 observation/field/table rows from 0 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 35 regular files and read 6 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [u-atomic-raw-20261005.tar.gz.001.csv](u-atomic-raw-20261005.tar.gz.001.csv).
