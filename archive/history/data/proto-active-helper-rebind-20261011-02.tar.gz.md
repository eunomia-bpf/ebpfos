# proto-active-helper-rebind-20261011-02.tar.gz

Recorded 2026-10-10 from `results/proto-active-helper-rebind-20261011-02.tar.gz`. Run date 2026-10-11 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/runtime/active-helper-rebind/analysis.md](../../../experiments/proto/archive/runtime/active-helper-rebind/analysis.md):

> - `results/proto-active-helper-rebind-20261011-01/`: native completes 32 cases.
>   The original global BPF helper returning a nonzero 64-bit scalar admits;
>   its extension fails `-22`, after six instructions, because R0 must be in
>   `[0, 0]`. No compiled case executes. This image applies the enclosing
>   raw-tracepoint return restriction to the replacement. The final fixture
>   uses a zero-return helper and a shared result field, preserving its test
>   computation. This does not solve arbitrary Linux return-value lowering.
> - `results/proto-active-helper-rebind-20261011-02/`: native completes 32 cases;
>   both zero-return BPF programs admit. The first attach and detach produce
>   two passing mixed-version cases. Reattaching through libbpf's no-target
>   compatibility path fails `-EINVAL`; controller exits 14. Retained cases
>   are partial execution, not a completed matrix. Explicit target FD and
>   `version_step` on each attachment select `BPF_LINK_CREATE` and allow all
>   final changes. This run's BPF code sizes match the final run.
> - `results/proto-active-helper-rebind-20261011-03/`: preparation stops before
>   compilation or KVM because another workstream's header archive is absent. The
>   headers already extracted by this prototype's second attempt are compressed
>   here as `headers-and-build-source.tar.gz`, then reused by the final run.
>   This is small build source, not canonical IR, BTF or an image copy.

Recorded command/input/tool observations:

- `proto-active-helper-rebind-20261011-02/bpf-compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `proto-active-helper-rebind-20261011-02/compiled/kernel.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `proto-active-helper-rebind-20261011-02/native/kernel.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `proto-active-helper-rebind-20261011-02/native-disassembly.log.gz`: 253: R_X86_64_PLT32	__stack_chk_fail-0x4
- `proto-active-helper-rebind-20261011-02/native-disassembly.log.gz`: 4c1: R_X86_64_PLT32	__stack_chk_fail-0x4
- `proto-active-helper-rebind-20261011-02/compiled/extension-verifier.log.gz`: processed 8 insns (limit 1000000) max_states_per_insn 0 total_states 0 peak_states 0 mark_read 0
- `proto-active-helper-rebind-20261011-02/native/kernel.log.gz`: [    1.287433] busybox (68) used greatest stack depth: 13848 bytes left
- `proto-active-helper-rebind-20261011-02/native/kernel.log.gz`: [    1.388470] busybox (73) used greatest stack depth: 13800 bytes left
- `proto-active-helper-rebind-20261011-02/native/kernel.log.gz`: [    1.415999] control (75) used greatest stack depth: 13688 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 68 regular files and read 37 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-active-helper-rebind-20261011-02/compiled/base-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-active-helper-rebind-20261011-02/compiled/extension-admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-active-helper-rebind-20261011-02/compiled/base-admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-active-helper-rebind-20261011-02/compiled/extension-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-active-helper-rebind-20261011-02/native/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-active-helper-rebind-20261011-02.tar.gz.001.csv](proto-active-helper-rebind-20261011-02.tar.gz.001.csv).
