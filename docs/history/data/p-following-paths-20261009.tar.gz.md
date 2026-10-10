# p-following-paths-20261009.tar.gz

Recorded 2026-10-10 from `results/p-following-paths-20261009.tar.gz`. Run date 2026-10-09 (name); lane P; stored allocation 2,613,248 bytes.

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is p following paths 20261009. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-following-paths-20261009/baseline-family.log`: subprocess.CalledProcessError: Command '['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', '/workspaces/repository/.build/p-following-paths-baseline-kvm/lifted.bc', '-o', '/workspaces/repository/.build/p-following-paths-baseline-kvm/closure.o']' returned non-zero exit status 1.
- `p-following-paths-20261009/baseline-mc.json`: failure_forms[0].asm=.byte 0xf3,0x0f,0xa6,0xd0
- `p-following-paths-20261009/baseline-mc.json`: failure_forms[0].constraints=={ax},={cx},={si},{di},0,1,2,~{memory},~{dirflag},~{fpsr},~{flags}
- `p-following-paths-20261009/controls.log`: FAIL: test_locked_alignment_requires_every_incoming_path (__main__.InlineConstraints.test_locked_alignment_requires_every_incoming_path)
- `p-following-paths-20261009/controls.log`: AssertionError: 'xchgl' not found in '; ModuleID = \'/tmp/tmpbjrlfi8f/input.ll\'\nsource_filename = "/tmp/tmpbjrlfi8f/input.ll"\ntarget datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"\ntarget triple = "bpf"\n\ndefine i32 @loop(ptr %p, i32 %value, i1 %repeat) local_unnamed_addr {\nentry:\n  br label %header\n\nheader:                                           ; preds = %header, %entry\n  tail call void asm sideeffect "", "~{memory}"() #0\n  %0 = atomicrmw volatile xchg ptr %p, i32 %value seq_cst, align 4\n  tail call void asm sideeffect "", "~{memory}"() #0\n  %a = load volatile i32, ptr %p, align 4\n  br i1 %repeat, label %
- `p-following-paths-20261009/controls.log`: FAILED (failures=1)

The extract contains 25,402 observation/field/table rows from 8 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 23 regular files and read 16 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [p-following-paths-20261009.tar.gz.001.csv](p-following-paths-20261009.tar.gz.001.csv), [p-following-paths-20261009.tar.gz.002.csv](p-following-paths-20261009.tar.gz.002.csv), [p-following-paths-20261009.tar.gz.003.csv](p-following-paths-20261009.tar.gz.003.csv).
