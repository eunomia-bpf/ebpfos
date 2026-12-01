# p-terminal-trap-20261012.tar.gz

Recorded 2026-10-10 from `results/p-terminal-trap-20261012.tar.gz`. Run date 2026-10-12 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/terminal-trap-20261012.md](../../../experiments/p-asm-files/terminal-trap-20261012.md):

> Fixture-free #17, kernel `3efbed392`, is published at
> `.build/p-trap-context/fixture-free-image`; SHA256 `5595d6a577075294`.
> Its matching-BTF family load passes, with zero executions. WK alone measures
> original gains. Current APIC targets use MMIO; dispatch and buffer contracts
> remain SC/V work.
>
> Raw `results/p-terminal-trap-20261012/`, retained as
> `results/p-terminal-trap-20261012.tar.gz`; adjacent
> key CSV includes failed attempts and WK readback.

Recorded command/input/tool observations:

- `p-terminal-trap-20261012/attempt1/bpf-kernel.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #14 SMP PREEMPT Mon Oct 12 05:34:06 UTC 2026
- `p-terminal-trap-20261012/bpf-kernel.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #16 SMP PREEMPT Mon Oct 12 05:43:47 UTC 2026
- `p-terminal-trap-20261012/fixture-free-kernel.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #17 SMP PREEMPT Mon Oct 12 05:50:48 UTC 2026

Observed results (source statements, including failed attempts):

- `p-terminal-trap-20261012/attempt1/bpf-execution.log`: libbpf: prog 'terminal_trap_driver': BPF program load failed: -EINVAL
- `p-terminal-trap-20261012/attempt1/bpf-execution.log`: libbpf: prog 'terminal_trap_driver': failed to load: -EINVAL
- `p-terminal-trap-20261012/attempt1/bpf-execution.log`: libbpf: failed to load object '/closure.o'
- `p-terminal-trap-20261012/native-kvm.log`: Oops: invalid opcode: 0000 [#7] SMP
- `p-terminal-trap-20261012/native-kvm.log`: Oops: invalid opcode: 0000 [#8] SMP
- `p-terminal-trap-20261012/repair_env_string-codegen.log`: error: kernel-src/init/main.c:471:4: in function repair_env_string void (ptr, ptr): A call to built-in function 'memmove' is not supported.

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 176 regular files and read 105 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-terminal-trap-20261012.tar.gz.001.csv](p-terminal-trap-20261012.tar.gz.001.csv).
