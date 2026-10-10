# u-tracing-atomic-20261005.tar.gz

Recorded 2026-10-10 from `results/u-tracing-atomic-20261005.tar.gz`. Run date 2026-10-05 (name); lane U; stored allocation 10,108,928 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/u-imports/TRACING-ATOMIC.md](../../../experiments/u-imports/TRACING-ATOMIC.md):

> Raw output: `results/u-tracing-atomic-20261005/guest/{baseline,after-final}.log`,
> `kernel-build.log`, image hashes, and the compiled BPF object. The full image
> build initially stopped on another lane's uncommitted `typed_entry.c`; after
> that file was corrected, the same U kernel build linked and booted. The
> image includes concurrent shared-checkout work, while the atomic registration
> itself is committed separately in the kernel branch.

Recorded command/input/tool observations:

- `u-tracing-atomic-20261005/guest/after.log`: Booting from ROM...Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #13 SMP PREEMPT Mon Oct  5 07:45:44 UTC 2026
- `u-tracing-atomic-20261005/guest/after-final.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #13 SMP PREEMPT Mon Oct  5 07:45:44 UTC 2026
- `u-tracing-atomic-20261005/guest/baseline.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #12 SMP PREEMPT Mon Oct  5 07:30:17 UTC 2026

Observed results (source statements, including failed attempts):

- `u-tracing-atomic-20261005/guest/after.log`: libbpf: prog 'tracing_atomic_probe': BPF program load failed: -EACCES
- `u-tracing-atomic-20261005/guest/after.log`: libbpf: prog 'tracing_atomic_probe': failed to load: -EACCES
- `u-tracing-atomic-20261005/kernel-build.log`: Kernel: arch/x86/boot/bzImage is ready  (#13)
- `u-tracing-atomic-20261005/guest/rootfs/field-declaration.tsv`: rows=1
- `u-tracing-atomic-20261005/guest/after.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `u-tracing-atomic-20261005/guest/baseline.log`: calling kernel function bpf_ebpfos_effect_atomic_and8 is not allowed
- `u-tracing-atomic-20261005/guest/baseline.log`: processed 7 insns (limit 1000000) max_states_per_insn 0 total_states 0 peak_states 0 mark_read 0
- `u-tracing-atomic-20261005/guest/baseline.log`: KFUNC_LOAD flags=1024 result=-13

The extract contains 73 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 26 regular files and read 10 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

Extraction limitations; raw is retained for further review:

- u-tracing-atomic-20261005/guest/rootfs/field-declaration.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [u-tracing-atomic-20261005.tar.gz.001.csv](u-tracing-atomic-20261005.tar.gz.001.csv).
