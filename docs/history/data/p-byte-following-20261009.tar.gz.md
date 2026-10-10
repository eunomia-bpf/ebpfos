# p-byte-following-20261009.tar.gz

Recorded 2026-10-10 from `results/p-byte-following-20261009.tar.gz`. Run date 2026-10-09 (name); lane P; stored allocation 2,854,912 bytes.

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is p byte following 20261009. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `p-byte-following-20261009/versions.log`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `p-byte-following-20261009/baseline-control.log`: FAIL: test_locked_byte_masks_reuse_guaranteed_following_reads (__main__.InlineConstraints.test_locked_byte_masks_reuse_guaranteed_following_reads)
- `p-byte-following-20261009/baseline-control.log`: AssertionError: 'lock;' unexpectedly found in '; ModuleID = \'/tmp/tmp_ij2t0mw/input.ll\'\nsource_filename = "/tmp/tmp_ij2t0mw/input.ll"\ntarget datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"\ntarget triple = "bpf"\n\ndefine void @update(ptr %p, ptr nocapture readnone %other, i8 %mask, i1 %choice) local_unnamed_addr {\n  %byte = getelementptr inbounds i8, ptr %p, i64 6\n  tail call void asm sideeffect "lock; orb $1,$0", "=*m,q,*m,~{flags}"(ptr nonnull elementtype(i8) %byte, i8 %mask, ptr nonnull elementtype(i8) %byte) #0\n  br i1 %choice, label %left, label %right\n\ncommon.ret:                                       ; pred
- `p-byte-following-20261009/baseline-control.log`: FAILED (failures=1)
- `p-byte-following-20261009.tar.gz:artifact-counts`: regular_files=830
- `p-byte-following-20261009.tar.gz:artifact-counts`: member_bytes=10695022
- `p-byte-following-20261009.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=3

The extract contains 19,998 observation/field/table rows from 12 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 830 regular files and read 36 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [p-byte-following-20261009.tar.gz.001.csv](p-byte-following-20261009.tar.gz.001.csv), [p-byte-following-20261009.tar.gz.002.csv](p-byte-following-20261009.tar.gz.002.csv), [p-byte-following-20261009.tar.gz.003.csv](p-byte-following-20261009.tar.gz.003.csv).
