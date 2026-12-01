# u-generated-kfunc-final-20261005.tar.gz

Recorded 2026-10-10 from `results/u-generated-kfunc-final-20261005.tar.gz`. Run date 2026-10-05 (name); workstream U; stored allocation 7,323,648 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-u-imports-rounds.md](../../../docs/history/2026-10-10-u-imports-rounds.md):

> The generated 80-entry syscall include was also linked into the reused U
> kernel build and booted in a four-vCPU KVM guest. A load-only BPF object
> calls `get_random_u64`, a name present in the C++ generated include. The
> stock verifier rejected the ordinary sleepable syscall program with
> `calling kernel function get_random_u64 is not allowed` (`-EACCES`) and
> admitted the identical object with `BPF_F_EBPFOS_COMPONENT` (load result
> zero). The guest rebooted cleanly. This confirms that the generated BTF ID
> registration reached the running kernel and remained scoped to component
> programs; it does not show execution of the kfunc, a BusyBox component, or
> composition. Raw link and boot logs:
> `results/u-void-authority-20261005/{kernel-link.log,bzimage-build.log}`;
> raw guest and image hash: `results/u-generated-kfunc-final-20261005/`.
> The latest unified cohort still has **60/1,031 compiler candidates**;
> compiled/admitted/composed movement for that cohort is **0 / unmeasured /
> unmeasured**.

Recorded command/input/tool observations:

- `u-generated-kfunc-final-20261005/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #10 SMP PREEMPT Mon Oct  5 05:02:22 UTC 2026

Observed results (source statements, including failed attempts):

- `u-generated-kfunc-final-20261005/guest.log`: libbpf: prog 'generated_kfunc_probe': BPF program load failed: -EACCES
- `u-generated-kfunc-final-20261005/guest.log`: libbpf: prog 'generated_kfunc_probe': failed to load: -EACCES
- `u-generated-kfunc-final-20261005/qemu-exit-code.txt`: 0
- `u-generated-kfunc-final-20261005/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `u-generated-kfunc-final-20261005/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `u-generated-kfunc-final-20261005/guest.log`: calling kernel function get_random_u64 is not allowed
- `u-generated-kfunc-final-20261005/guest.log`: processed 1 insns (limit 1000000) max_states_per_insn 0 total_states 0 peak_states 0 mark_read 0
- `u-generated-kfunc-final-20261005/guest.log`: KFUNC_LOAD flags=1040 result=0

The extract contains 16 observation/field/table rows from 0 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 15 regular files and read 4 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [u-generated-kfunc-final-20261005.tar.gz.001.csv](u-generated-kfunc-final-20261005.tar.gz.001.csv).
