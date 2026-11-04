# p-vector-access-20261011.tar.gz

Recorded 2026-10-10 from `results/p-vector-access-20261011.tar.gz`. Run date 2026-10-11 (name); lane P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/BATCH.md](../../../experiments/p-asm-files/BATCH.md):

> Vector-access screen CSV cites
> `results/p-vector-access-20261011.tar.gz`
> (expanded `results/p-vector-access-20261011/`). Frozen compiler
> `fc18c99971aa`, LLVM 18.1.3; candidate withdrawn, no KVM or full batch.

Recorded command/input/tool observations:

- `p-vector-access-20261011/build-candidate-command.txt`: clang++-18 -O0 -fPIC -shared candidate/tools/componentizer/plan/x86_ir_pass.cpp -o candidate.so $(llvm-config-18 --cxxflags --ldflags --libs all --system-libs) -std=c++17
- `p-vector-access-20261011/build-baseline-command.txt`: clang++-18 -O0 -fPIC -shared tools/componentizer/plan/x86_ir_pass.cpp -o baseline.so $(llvm-config-18 --cxxflags --ldflags --libs all --system-libs) -std=c++17
- `p-vector-access-20261011/toolchain.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `p-vector-access-20261011/host-candidate.log`: FAIL: test_discarded_source_reads_still_access_the_complete_operand (__main__.VectorAccess.test_discarded_source_reads_still_access_the_complete_operand) (body='movdqu (%rdi),%xmm0')
- `p-vector-access-20261011/host-candidate.log`: AssertionError: ' asm ' unexpectedly found in '; ModuleID = \'/tmp/tmpfj6pfw63/input.ll\'\nsource_filename = "/tmp/tmpfj6pfw63/input.ll"\ntarget datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"\ntarget triple = "bpf"\n\ndefine void @probe(ptr %p) local_unnamed_addr {\n  tail call void asm sideeffect "movdqu (%rdi),%xmm0", "{di},~{xmm0},~{memory},~{flags}"(ptr %p) #0, !ebpfos.asm.mc-refusal !0\n  ret void\n}\n\nattributes #0 = { nounwind }\n\n!0 = !{!"", !"unsupported clobber {xmm0}", i32 0}\n'
- `p-vector-access-20261011/build-candidate-command.txt`: clang++-18 -O0 -fPIC -shared candidate/tools/componentizer/plan/x86_ir_pass.cpp -o candidate.so $(llvm-config-18 --cxxflags --ldflags --libs all --system-libs) -std=c++17
- `p-vector-access-20261011/host-baseline.log`: FAIL: test_overwritten_stores_keep_both_source_writes (__main__.VectorAccess.test_overwritten_stores_keep_both_source_writes) (move='vmovq')
- `p-vector-access-20261011/host-baseline.log`: AssertionError: ' asm ' unexpectedly found in '; ModuleID = \'/tmp/tmpk9htibg8/input.ll\'\nsource_filename = "/tmp/tmpk9htibg8/input.ll"\ntarget datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"\ntarget triple = "bpf"\n\ndefine void @probe(ptr %p) local_unnamed_addr {\n  tail call void asm sideeffect "vpxor %xmm0,%xmm0,%xmm0;vmovq %xmm0,(%rdi);vmovq %xmm0,(%rdi)", "{di},~{xmm0},~{memory},~{flags}"(ptr %p) #0, !ebpfos.asm.mc-refusal !0\n  ret void\n}\n\nattributes #0 = { nounwind }\n\n!0 = !{!"", !"unsupported clobber {xmm0}", i32 0}\n'
- `p-vector-access-20261011/host-baseline.log`: FAILED (failures=9)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 20 regular files and read 12 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-vector-access-20261011.tar.gz.001.csv](p-vector-access-20261011.tar.gz.001.csv).
