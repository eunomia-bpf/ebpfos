# u-current-task-control-20261010.tar.gz

Recorded 2026-10-10 from `results/u-current-task-control-20261010.tar.gz`. Run date 2026-10-10 (name); workstream U; stored allocation 3,375,104 bytes.

The existing committed analysis describes the experiment and its inputs:

From [tests/typed-kernel-memory/README.md](../../../tests/typed-kernel-memory/README.md):

> The compiler binding for a single current-task pattern is held and removed.
> This is a direct diagnostic using the **existing** KOperation emitter and the
> unchanged canonical `task_prio` body, not a product lowering. Kernel
> `ac2b96f21` moves the unchanged syscall test-run implementation into BPF core
> so the matching CONFIG_NET=n configuration can execute it; verifier analysis
> and limits are unchanged. It does not install the unsafe field hook.
>
> ```sh
> python3 tests/typed-kernel-memory/run_current_task.py \
>   --bpf-image .build/u-endstate-kernel/arch/x86/boot/bzImage \
>   --btf .build/u-endstate-kernel/vmlinux \
>   --out results/u-current-task-control-20261010/core-test-run
> ```
>
> Canonical native image hash is unchanged above; the follow-up image SHA256 is
> `75fbd5d403be282215979348837e673c047eae4cf8a7dd75704af9770156ae5d`.
> Both use canonical configuration SHA256
> `758a32380d2a6aa473041b4ddf06d448bfc3982d3e40f20d168f6f666c10e906`.
> Four-vCPU KVM admits the inlined body in **four processed instructions**:
> `R0=trusted_ptr_task_struct()`, then `*(u32 *)(r0 +108)` and subtract 100.
> Exported JIT bytes contain one GS-relative MOV and the source field read;
> there is no native helper call for this producer.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-current-task-control-20261010/kernel-build.log`: a   t25i | c# d_e_failnwea y_s__CiOnNlCiAnTe( ac,l abs)s _a# ##_#n abm
- `u-current-task-control-20261010/kernel-build.log`: 294 | st  a168t | i#c  d_e_failnwea y_s__aicnqluiinree sc_lcatsxs__l#o#c_kn(a.m.e.#)# __t_ cctlxa_sbst_f#_#a_cnqaumier#e#se(x_t_#V#A__cAoRnGsSt_r_u)c
- `u-current-task-control-20261010/core-test-run/summary.json`: admitted=true
- `u-current-task-control-20261010/global-control/summary.json`: admitted=false
- `u-current-task-control-20261010/kernel-build.log`: CC      kernel/panic.o
- `u-current-task-control-20261010.tar.gz:artifact-counts`: regular_files=36
- `u-current-task-control-20261010.tar.gz:artifact-counts`: member_bytes=106647373
- `u-current-task-control-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=1

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 36 regular files and read 23 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [u-current-task-control-20261010.tar.gz.001.csv](u-current-task-control-20261010.tar.gz.001.csv).
