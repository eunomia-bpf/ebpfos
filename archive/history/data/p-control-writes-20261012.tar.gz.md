# p-control-writes-20261012.tar.gz

Recorded 2026-10-10 from `results/p-control-writes-20261012.tar.gz`. Run date 2026-10-12 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/control-writes-20261012.md](../../../experiments/p-asm-files/control-writes-20261012.md):

> Raw: `results/p-control-writes-20261012/` (compressed after publication); key CSV. Linux 7.1.8 build #20 supplies the differential; fixture-free #21 loads freshly bound family code (303 JIT bytes, zero executed cases). Published substrate: `f6a84c955`; hashes/removal checks: `final-context.json`. Matching-configuration #21 is retained at `.build/p-control-writes/image`; WK's pending `e538a77cc` refresh is preserved. No second full run.

Recorded command/input/tool observations:

- `p-control-writes-20261012/family/bpf-kernel.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #20 SMP PREEMPT Mon Oct 12 10:48:53 UTC 2026
- `p-control-writes-20261012/family/native-kernel.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #20 SMP PREEMPT Mon Oct 12 10:48:53 UTC 2026
- `p-control-writes-20261012/fixture-free-load/admission-kernel.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #21 SMP PREEMPT Mon Oct 12 11:08:29 UTC 2026

Observed results (source statements, including failed attempts):

- `p-control-writes-20261012/assembly-build.log`: .build/p-next-family/compiler/tools/componentizer/plan/koperation_data.h:752:10: fatal error: 'buffer_stos_data.h' file not found
- `p-control-writes-20261012/assembly-live-build.log`: tools/componentizer/plan/../idioms/../btf_image.h:4:10: fatal error: 'bpf/btf.h' file not found
- `p-control-writes-20261012/assembly-build.log`: In file included from .build/p-next-family/compiler/tools/componentizer/plan/x86_ir_pass.cpp:34:
- `p-control-writes-20261012/assembly-build.log`: 1 error generated.
- `p-control-writes-20261012/trap-helper-controls.log`: FAIL: test_file_terminal_requires_original_noreturn_and_image_binding (__main__.TrapContext.test_file_terminal_requires_original_noreturn_and_image_binding) (noreturn=True, binding=True)
- `p-control-writes-20261012/trap-helper-controls.log`: AssertionError: '.pushsection .ebpfos.exceptions' not found in '; ModuleID = \'/tmp/tmp3s7nk3a8/output.bc\'\nsource_filename = "/tmp/tmp3s7nk3a8/input.ll"\ntarget triple = "x86_64-pc-linux-gnu"\n\n@__ebpfos_ud2_entries = private constant [35 x i8] c"asm_exc_invalid_op\\0Aexc_invalid_op\\0A\\00", section ".ebpfos.exceptions"\n@llvm.compiler.used = appending global [1 x ptr] [ptr @__ebpfos_ud2_entries], section "llvm.metadata"\n\n; Function Attrs: noreturn\ndefine void @probe() #0 !dbg !4 {\nmachine.entry:\n  br label %pc.0, !dbg !7\n\npc.0:                                             ; preds = %machine.entry\n  %0 = call i64 asm side
- `p-control-writes-20261012/trap-helper-controls.log`: FAILED (failures=1)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 244 regular files and read 142 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- p-control-writes-20261012/originals-objects.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [p-control-writes-20261012.tar.gz.001.csv](p-control-writes-20261012.tar.gz.001.csv).
