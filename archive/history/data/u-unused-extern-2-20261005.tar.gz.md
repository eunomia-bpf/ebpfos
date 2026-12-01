# u-unused-extern-2-20261005.tar.gz

Recorded 2026-10-10 from `results/u-unused-extern-2-20261005.tar.gz`. Run date 2026-10-05 (name); workstream U; stored allocation 106,496 bytes.

The existing committed analysis describes the experiment and its inputs:

From [archive/experiments/u-imports/UNUSED-EXTERNS.md](../../archive/experiments/u-imports/UNUSED-EXTERNS.md):

> All 24 same-image units rebuilt; **24/24** reported BTF-only relocations
> are now absent. A second four-vCPU KVM load produced 24/24 verdicts and
> `F_GUEST_END`: **24 compiled / 0 admitted** both before and after this
> follow-up. Three first diagnostics moved: two to the missing component
> fault import and one to another tracepoint variable. No component was
> bound or run by this load-only probe. Raw output is under
> `results/u-unused-extern-2-20261005/` (`comparison.tsv`, `guest.log`,
> `decoded-guest.log`, `stock-loads.tsv`).

Recorded command/input/tool observations:

- `u-unused-extern-2-20261005/decoded-guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026

Observed results (source statements, including failed attempts):

- `u-unused-extern-2-20261005/compiler-logs/5883-5.log`: indirect_target	rcu_gp_fqs_loop	platform_probe_fail	native_import
- `u-unused-extern-2-20261005/compiler-logs/5883-5.log`: indirect_target	__SCT__amd_pmu_branch_hw_config	platform_probe_fail	native_import
- `u-unused-extern-2-20261005/qemu-exit-code.txt`: 0
- `u-unused-extern-2-20261005/object-sha256.tsv`: rows=24
- `u-unused-extern-2-20261005/decoded-guest.log`: processed 3 insns (limit 1000000) max_states_per_insn 0 total_states 0 peak_states 0 mark_read 0
- `u-unused-extern-2-20261005/decoded-guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `u-unused-extern-2-20261005/decoded-guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)

The extract contains 1,167 observation/field/table rows from 53 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 779 regular files and read 418 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [u-unused-extern-2-20261005.tar.gz.001.csv](u-unused-extern-2-20261005.tar.gz.001.csv).
