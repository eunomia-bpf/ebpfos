# proto-nofault-copy-verified-steps-20261012-01.tar.gz

Recorded 2026-10-10 from `results/proto-nofault-copy-verified-steps-20261012-01.tar.gz`. Run date 2026-10-12 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is proto nofault copy verified steps 20261012 01. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `proto-nofault-copy-verified-steps-20261012-01/compiled-fields/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #9 SMP PREEMPT Mon Oct 12 11:47:48 UTC 2026
- `proto-nofault-copy-verified-steps-20261012-01/compiled-second/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #9 SMP PREEMPT Mon Oct 12 11:47:48 UTC 2026
- `proto-nofault-copy-verified-steps-20261012-01/compiled-checked/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #9 SMP PREEMPT Mon Oct 12 11:47:48 UTC 2026

Observed results (source statements, including failed attempts):

- `proto-nofault-copy-verified-steps-20261012-01/nofault-shape-1b.log.gz`: LLVM ERROR: Pointer or aggregate still crosses a cut
- `proto-nofault-copy-verified-steps-20261012-01/compiled-fields/control.log.gz`: libbpf: prog 'nofault_entry': BPF program load failed: -EACCES
- `proto-nofault-copy-verified-steps-20261012-01/codegen-1.log.gz`: {"argv": ["llc-18", "-mtriple=bpf", "-mcpu=v3", "-stack-size-section", "-filetype=obj", "/workspaces/repository/results/proto-nofault-copy-verified-steps-20261012-01/work/ready-1.bc", "-o", "/workspaces/repository/results/proto-nofault-copy-verified-steps-20261012-01/work/1.o"], "rc": 0}
- `proto-nofault-copy-verified-steps-20261012-01/build-field_authority.log.gz`: {"argv": ["clang-18", "-O2", "-I", ".build/v-buffer-contract-20261012/source/tools/lib", "-I", ".build/v-buffer-contract-20261012/source/tools/include", "-I", ".build/v-buffer-contract-20261012/source/tools/include/uapi", "-c", "experiments/proto/nofault-copy-verified-steps/field_authority.c", "-o", "results/proto-nofault-copy-verified-steps-20261012-01/work/field_authority.o"], "rc": 0}
- `proto-nofault-copy-verified-steps-20261012-01/link-16.log.gz`: {"argv": ["llvm-link-18", "/workspaces/repository/results/proto-nofault-copy-verified-steps-20261012-01/work/unit.bc", "/workspaces/repository/results/proto-nofault-copy-verified-steps-20261012-01/work/allowed.bc", "/workspaces/repository/results/proto-nofault-copy-verified-steps-20261012-01/work/driver-16.bc", "-o", "/workspaces/repository/results/proto-nofault-copy-verified-steps-20261012-01/work/combined-16.bc"], "rc": 0}
- `proto-nofault-copy-verified-steps-20261012-01/native/kernel.log.gz`: [    0.483429] busybox (72) used greatest stack depth: 13848 bytes left
- `proto-nofault-copy-verified-steps-20261012-01/native/kernel.log.gz`: [    0.501967] busybox (77) used greatest stack depth: 13536 bytes left
- `proto-nofault-copy-verified-steps-20261012-01/clean-16.log.gz`: {"argv": ["opt-18", "-passes=adce,verify", "/workspaces/repository/results/proto-nofault-copy-verified-steps-20261012-01/work/combined-16.bc", "-o", "/workspaces/repository/results/proto-nofault-copy-verified-steps-20261012-01/work/clean-16.bc"], "rc": 0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 2,291 regular files and read 119 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-nofault-copy-verified-steps-20261012-01.tar.gz.001.csv](proto-nofault-copy-verified-steps-20261012-01.tar.gz.001.csv).
