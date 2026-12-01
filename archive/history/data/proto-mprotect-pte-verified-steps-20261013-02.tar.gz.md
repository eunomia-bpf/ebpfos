# proto-mprotect-pte-verified-steps-20261013-02.tar.gz

Recorded 2026-10-10 from `results/proto-mprotect-pte-verified-steps-20261013-02.tar.gz`. Run date 2026-10-13 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [docs/lessons/px2-verifier-log-capacity.md](../../../docs/lessons/px2-verifier-log-capacity.md):

> The protection-batch scan prototype/CSVs
> repeats the negative-log saturation: its first uncut load returns ENOSPC
> with 67,108,863 bytes, while the tail records the 8,193-jump stop. The
> `results/proto-mprotect-pte-verified-steps-20261013-02/` KVM guest reloads
> only the exact uncut object on the same image using level-four statistics.
> E2BIG confirms 351,946 processed instructions, 9,609 states and 1,999 peak
> states, matching the saturated attempt. It executes no source entry;
> 5,372 separate native/JIT comparisons and complete accepted-step logs remain
> in `-01/`. Future negative controls use compact logging. No program or
> verifier budget changes to repair the diagnostic.

Recorded command/input/tool observations:

- `proto-mprotect-pte-verified-steps-20261013-02/compiled/kernel.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `proto-mprotect-pte-verified-steps-20261013-02/compiled/control.log.gz`: libbpf: prog 'lookup_entry': BPF program load failed: -E2BIG
- `proto-mprotect-pte-verified-steps-20261013-02/compiled/control.log.gz`: libbpf: prog 'lookup_entry': failed to load: -E2BIG
- `proto-mprotect-pte-verified-steps-20261013-02/control-build.log.gz`: {"argv": ["clang++-18", "-O2", "-Wall", "-Wextra", "-Werror", "-static", "-I", "/workspaces/repository/kernel/tools/lib", "-I", "/workspaces/repository/kernel/tools/include", "/workspaces/repository/results/proto-mprotect-pte-verified-steps-20261013-02/work/retry.cpp", "/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a", "-lelf", "-lz", "-lzstd", "-o", "/workspaces/repository/results/proto-mprotect-pte-verified-steps-20261013-02/work/retry"], "rc": 0}
- `proto-mprotect-pte-verified-steps-20261013-02/compiled/0-verifier.log.gz`: stack depth 0+40+0+0
- `proto-mprotect-pte-verified-steps-20261013-02/compiled/0-verifier.log.gz`: processed 351946 insns (limit 1000000) max_states_per_insn 4 total_states 9609 peak_states 1999 mark_read 0
- `proto-mprotect-pte-verified-steps-20261013-02/compiled/control.log.gz`: libbpf: failed to load object '/0.o'
- `proto-mprotect-pte-verified-steps-20261013-02/compiled-serial.log.gz`: PROTO_RESULTS_BEGIN
- `proto-mprotect-pte-verified-steps-20261013-02/compiled-serial.log.gz`: PROTO_RESULTS_END

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 19 regular files and read 12 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-mprotect-pte-verified-steps-20261013-02/compiled/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-mprotect-pte-verified-steps-20261013-02.tar.gz.001.csv](proto-mprotect-pte-verified-steps-20261013-02.tar.gz.001.csv).
