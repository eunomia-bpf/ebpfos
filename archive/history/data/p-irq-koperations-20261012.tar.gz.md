# p-irq-koperations-20261012.tar.gz

Recorded 2026-10-10 from `results/p-irq-koperations-20261012.tar.gz`. Run date 2026-10-12 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/irq-koperations-20261012.md](../../../experiments/p-asm-files/irq-koperations-20261012.md):

> Raw: `results/p-irq-koperations-20261012/` (root-level `.tar.gz` after publication); key CSV. LLVM 18.1.3; separate four-vCPU KVM native/eBPF guests, Linux L1 #8. Private `3fde97bea` source plus published P changes and disabled native oracles; exact compiler/kernel overlays retained. Family: 92 processed instructions / 340 JIT bytes, unchanged limits. Two token controls admit; five refuse. The older-image affected object is byte-identical to baseline and retains real unresolved helper obligations. WK needs a fixture-free image containing the descriptor.

Recorded command/input/tool observations:

- `p-irq-koperations-20261012/family-final/bpf-kernel.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #8 SMP PREEMPT Mon Oct 12 00:41:43 UTC 2026
- `p-irq-koperations-20261012/family-final/native-kernel.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #8 SMP PREEMPT Mon Oct 12 00:41:43 UTC 2026

Observed results (source statements, including failed attempts):

- `p-irq-koperations-20261012/family/codegen.log`: <inline asm>:1:2: error: invalid register/token name
- `p-irq-koperations-20261012/family.log`: subprocess.CalledProcessError: Command '['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', '/workspaces/repository/.build/p-user-window-20261011/family-irq/lifted.bc', '-o', '/workspaces/repository/.build/p-user-window-20261011/family-irq/closure.o']' returned non-zero exit status 1.
- `p-irq-koperations-20261012/family-final/bpf-kernel.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `p-irq-koperations-20261012/family-final/bpf-kernel.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `p-irq-koperations-20261012/load-controls.log`: CONTROL,out_of_order,rejected,13,"cannot restore irq state out of order, expected id=2 acquired at insn_idx=5"
- `p-irq-koperations-20261012/load-controls.log`: CONTROL,token_overwrite,rejected,22,"expected an initialized irq flag as arg#0"
- `p-irq-koperations-20261012/load-controls.log`: CONTROL,ordinary_descriptor,rejected,13,"KOperation btf_id 28068 cannot be called as a kernel function"

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 141 regular files and read 74 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-irq-koperations-20261012.tar.gz.001.csv](p-irq-koperations-20261012.tar.gz.001.csv).
