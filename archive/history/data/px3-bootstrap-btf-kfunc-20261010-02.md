# px3-bootstrap-btf-kfunc-20261010-02

Recorded 2026-10-10 from `results/px3-bootstrap-btf-kfunc-20261010-02`. Run date 2026-10-10 (name); workstream PX3; stored allocation 2,347,008 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/native-abi/bootstrap-btf-kfunc/README.md](../../../experiments/proto/archive/native-abi/bootstrap-btf-kfunc/README.md):

> **Identity and raw path.** Source kernel
> `c8da94d597d1d356fc3af0563133a1d0b33c5308`; guest
> `Linux 7.1.8-px3-boot-btf #1 SMP PREEMPT`, built October 10 at 02:55:29 UTC
> with Clang/LLD 18.1.3 and pahole 1.25. BTF, full native Clang LTO and
> `BPF_JIT_ALWAYS_ON` are enabled; `CONFIG_EBPFOS=n`, with the existing
> `CONFIG_EBPFOS_KOPERATION=y` substrate present but unused by these components.
> Passing evidence is in `results/px3-bootstrap-btf-kfunc-20261010-02/`:
> compressed serial diagnostics, bytecode, ELF relocations, native overlay patch,
> config and build output, plus `summary.json` and the KVM command.
> `results/px3-bootstrap-btf-kfunc-20261010-01/build.log.gz` retains an initial
> native build failure from using the classic instruction member instead of
> `insnsi`; that attempt did not run a guest.

Recorded command/input/tool observations:

- `px3-bootstrap-btf-kfunc-20261010-02/linux-console.log.gz`: Linux version 7.1.8-px3-boot-btf (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct 10 02:55:29 UTC 2026

Observed results (source statements, including failed attempts):

- `px3-bootstrap-btf-kfunc-20261010-02/linux-console.log.gz`: PX3_BTF_VERIFIER: calling kernel function bpf_rcu_read_lock is not allowed
- `px3-bootstrap-btf-kfunc-20261010-02/linux-console.log.gz`: PX3_BTF_VERIFIER: calling kernel function bpf_rcu_read_unlock is not allowed
- `px3-bootstrap-btf-kfunc-20261010-02/linux-console.log.gz`: PX3_BTF_VERIFIER: processed 2 insns (limit 1000000) max_states_per_insn 0 total_states 0 peak_states 0 mark_read 0
- `px3-bootstrap-btf-kfunc-20261010-02/linux-console.log.gz`: PX3_BTF_RESULT stage=pre_workqueues component=constant error=0 value=74565 jited=1 jit_bytes=27 verified=2 preempt_delta=0 irq_changed=0
- `px3-bootstrap-btf-kfunc-20261010-02/summary.json`: results[27].error=-22
- `px3-bootstrap-btf-kfunc-20261010-02:artifact-counts`: regular_files=18
- `px3-bootstrap-btf-kfunc-20261010-02:artifact-counts`: member_bytes=2281563

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 18 regular files and read 11 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [px3-bootstrap-btf-kfunc-20261010-02.001.csv](px3-bootstrap-btf-kfunc-20261010-02.001.csv).
