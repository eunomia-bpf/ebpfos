# u-vdso-retain-20261005.tar.gz

Recorded 2026-10-10 from `results/u-vdso-retain-20261005.tar.gz`. Run date 2026-10-05 (name); workstream U; stored allocation 499,712 bytes.

The existing committed analysis describes the experiment and its inputs:

From [archive/experiments/u-imports/INDIRECT-FALLBACK-RETENTION.md](../../archive/experiments/u-imports/INDIRECT-FALLBACK-RETENTION.md):

> On the matching 260 image, `special_mapping_fault` previously compiled but
> the guest denied native `vdso_fault` (`calling kernel function ... is not
> allowed`). With the retention rule, its BPF object contains a local
> `vdso_fault` function and no undefined `vdso_fault` symbol. A fresh four-vCPU
> KVM load moved the first failure to an absent BTF VAR for `phys_base`.
> Compiled **1→1**, stock admitted **0→0**, composed **0→0** for this focused
> root. The native call permission barrier cleared; the missing VAR prevents
> an admission claim. Raw compiler, ELF and guest output:
> `results/u-vdso-retain-20261005.tar.gz`. The 260 cohort has 991 roots; this
> focused result does not change its measured 143 compiled / 22 admitted /
> 18 running count. A matching c775 full round is in progress.

Recorded command/input/tool observations:

- `u-vdso-retain-20261005/guest-wire.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Mon Oct  5 14:58:21 UTC 2026
- `u-vdso-retain-20261005/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Mon Oct  5 14:58:21 UTC 2026

Observed results (source statements, including failed attempts):

- `u-vdso-retain-20261005/guest.log`: PROGRAM ebpfos_program FAIL fd=-2
- `u-vdso-retain-20261005/outcomes.tsv`: counts.first_failure_stage.=1
- `u-vdso-retain-20261005/build.tsv`: rows=1
- `u-vdso-retain-20261005/build.tsv`: counts.stage.built=1
- `u-vdso-retain-20261005/build.tsv`: counts.reason.=1
- `u-vdso-retain-20261005/whole-0.log`: indirect_candidates	input_pass_values	3619	74	type
- `u-vdso-retain-20261005.tar.gz:artifact-counts`: regular_files=84
- `u-vdso-retain-20261005.tar.gz:artifact-counts`: member_bytes=2638794

The extract contains 10,162 observation/field/table rows from 17 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 84 regular files and read 49 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [u-vdso-retain-20261005.tar.gz.001.csv](u-vdso-retain-20261005.tar.gz.001.csv), [u-vdso-retain-20261005.tar.gz.002.csv](u-vdso-retain-20261005.tar.gz.002.csv).
