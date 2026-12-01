# p-user-window-20261011.tar.gz

Recorded 2026-10-10 from `results/p-user-window-20261011.tar.gz`. Run date 2026-10-11 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/user-window-20261011.md](../../../experiments/p-asm-files/user-window-20261011.md):

> Key CSV; raw `results/p-user-window-20261011/`, compressed as `results/p-user-window-20261011.tar.gz`. LLVM/Clang 18.1.3, LLD 18.1.3; fresh Linux L1 `7.1.8` image #3 built from `3fde97bea` plus this substrate patch and a native family oracle. Separate four-vCPU KVM guests; the BPF family admits at 89 processed instructions / 360 JIT bytes, limits unchanged. The later concurrent kernel `172e759b3` is outside this image's source baseline. Combined discoverable registry capacity expands beyond the former mixed 256; program limits do not change.

Recorded command/input/tool observations:

- `p-user-window-20261011/initial-window-registration-debug.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct 11 22:47:39 UTC 2026
- `p-user-window-20261011/initial-window-registration.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct 11 22:47:39 UTC 2026

Observed results (source statements, including failed attempts):

- `p-user-window-20261011/assembly-source-rsp-build.log`: clang++-18: error: no such file or directory: '.build/p-user-window-20261011/compiler/plan/x86_ir_pass.cpp'
- `p-user-window-20261011/bindings-build.log.gz`: /usr/bin/ld: failed to set dynamic section sizes: bad value
- `p-user-window-20261011/bindings-build.log.gz`: clang++-18: error: linker command failed with exit code 1 (use -v to see invocation)
- `p-user-window-20261011/kernel-registry-repair-build.log`: Kernel: arch/x86/boot/bzImage is ready  (#2)
- `p-user-window-20261011/kernel-snapshot-repair-build.log`: Kernel: arch/x86/boot/bzImage is ready  (#3)
- `p-user-window-20261011/preparation-notes.txt`: Additional terminal-only preparation failures: initial pkg-config libbpf lookup/dev headers unavailable; wrong frozen compiler relative path compiler/plan instead of compiler/tools/componentizer/plan corrected before successful build; raw control compile initially omitted kernel/tools/include/uapi, so KOperation pseudo encodings were undeclared (retained controls/build.log); first source-RSP host assertion expected requirements refusal, but the requirements pass accepts the now-retargeted register intrinsics (host-controls-rsp retained); first identity extraction expected Linux at column zero, while serial includes ANSI clear-screen

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 313 regular files and read 180 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-user-window-20261011.tar.gz.001.csv](p-user-window-20261011.tar.gz.001.csv).
