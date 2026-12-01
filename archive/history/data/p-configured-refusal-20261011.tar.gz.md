# p-configured-refusal-20261011.tar.gz

Recorded 2026-10-10 from `results/p-configured-refusal-20261011.tar.gz`. Run date 2026-10-11 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/BATCH.md](../../../experiments/p-asm-files/BATCH.md):

> Configured refusal CSV, raw
> `results/p-configured-refusal-20261011.tar.gz`: LLVM 18.1.3; only the named
> canonical `_copy_from_user` unit is extracted and lowered, with WK `002309`
> bindings and the same configured features/BTF. FSRM bit 580 is false, so
> the NOT-feature alternative selects `CALL64pcrel32` at the type-3 exception
> site. The decoder keeps its refusal; the residual report now names that CALL
> rather than the original MOVSB and an invented register-binding gap.
> The two original IR files differ only in one refusal metadata string.
> STAC/CLAC and the CALL's exception/stack context remain unresolved; no body
> code generation, admission or execution ran. Raw retains both failing
> baseline controls, the corrected candidate controls, source dependencies
> and the initial mistakes (target-named gzip logs used as plugins; a test
> incorrectly rejecting the existing BPF proof assembly). WK alone measures
> image gains; latest completed WK still has no P admission losses.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-configured-refusal-20261011/tests-after.log`: FAIL: test_exception_diagnostic_uses_the_configured_alternative (__main__.McRefusal.test_exception_diagnostic_uses_the_configured_alternative)
- `p-configured-refusal-20261011/tests-after.log`: AssertionError: ' asm ' unexpectedly found in '; ModuleID = \'/tmp/tmpif2r0s9b/input.ll\'\nsource_filename = "/tmp/tmpif2r0s9b/input.ll"\ntarget datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"\ntarget triple = "bpf"\n\ndefine { i64, ptr, ptr } @probe() {\n  call void asm sideeffect "", "~{memory}"()\n  %1 = call { i64, ptr, ptr } @p.inline.mc(i64 1, ptr null, ptr null)\n  call void asm sideeffect "", "~{memory}"()\n  ret { i64, ptr, ptr } %1\n}\n\n; Function Attrs: alwaysinline\ndefine private { i64, ptr, ptr } @p.inline.mc(i64 %0, ptr %1, ptr %2) #0 {\nmachine.entry:\n  br label %pc.0\n\npc.0:
- `p-configured-refusal-20261011/tests-after.log`: FAILED (failures=1)
- `p-configured-refusal-20261011/tests-before-final.log`: FAILED (failures=2)
- `p-configured-refusal-20261011/candidate-require.log`: error: unlowered x86 assembly: opcode=STAC; effect instruction requires its lowering: STAC in _copy_from_user
- `p-configured-refusal-20261011/invalid-artifact-repeat.log`: LLVM ERROR: Could not load library '/tmp/p-core-rep-20261011/kop-bindings.so': /tmp/p-core-rep-20261011/kop-bindings.so: invalid ELF header

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 71 regular files and read 18 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-configured-refusal-20261011.tar.gz.001.csv](p-configured-refusal-20261011.tar.gz.001.csv).
