# p-rdmsr-unchecked-20261011.tar.gz

Recorded 2026-10-10 from `results/p-rdmsr-unchecked-20261011.tar.gz`. Run date 2026-10-11 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/rdmsr-unchecked-20261011.md](../../../experiments/p-asm-files/rdmsr-unchecked-20261011.md):

> Key CSV; raw `results/p-rdmsr-unchecked-20261011/`, compressed as `results/p-rdmsr-unchecked-20261011.tar.gz`. Clang/LLVM/LLD 18.1.3; separate four-vCPU Linux L1 `7.1.8` #4 guests, a private fresh build based on `3fde97bea` plus the tested window/type-9 patches and native oracles. The family admits at 328 processed instructions / 320 JIT bytes, limits unchanged. Native/JIT fault IPs, physical registers and unwound addresses are not equal-source observations; the complete compiled exception-handler closure remains open.

Recorded command/input/tool observations:

- `p-rdmsr-unchecked-20261011/family/native-kernel.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #3 SMP PREEMPT Sun Oct 11 23:11:10 UTC 2026
- `p-rdmsr-unchecked-20261011/family-final/bpf-kernel.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #4 SMP PREEMPT Sun Oct 11 23:22:17 UTC 2026
- `p-rdmsr-unchecked-20261011/family-final/native-kernel.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #4 SMP PREEMPT Sun Oct 11 23:22:17 UTC 2026

Observed results (source statements, including failed attempts):

- `p-rdmsr-unchecked-20261011/family/native-kernel.log`: calibrate_delay_direct() failed to get a good estimate for loops_per_jiffy.
- `p-rdmsr-unchecked-20261011/family-final/bpf-kernel.log`: calibrate_delay_direct() failed to get a good estimate for loops_per_jiffy.
- `p-rdmsr-unchecked-20261011/family/native-kernel.log`: Unknown kernel command line parameters "p_rdmsr_unchecked_native", will be passed to user space.
- `p-rdmsr-unchecked-20261011/family/native-kernel.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `p-rdmsr-unchecked-20261011/kernel-build.log`: make[1]: *** [/workspaces/repository/.build/p-user-window-20261011/source/Makefile:248: __sub-make] Error 2
- `p-rdmsr-unchecked-20261011/kernel-build.log`: make: *** [Makefile:248: __sub-make] Error 2
- `p-rdmsr-unchecked-20261011/preparation-notes.txt`: The first rebind command started before the shared-plugin build completed and failed to load the absent bindings-rdmsr-final.so. No emission or guest followed from it; the successful post-completion rebind is retained separately and its object equals the loaded family object byte for byte. Initial kernel link names and premature old-image boot are retained, not claimed as final differential.

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 99 regular files and read 60 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-rdmsr-unchecked-20261011.tar.gz.001.csv](p-rdmsr-unchecked-20261011.tar.gz.001.csv).
