# p-locked-bits-kop-20261009.tar.gz

Recorded 2026-10-10 from `results/p-locked-bits-kop-20261009.tar.gz`. Run date 2026-10-09 (name); lane P; stored allocation 3,284,992 bytes.

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is p locked bits kop 20261009. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-locked-bits-kop-20261009/baseline-control.log`: FAIL: test_unproved_locked_bit64_uses_existing_carry_recipes (__main__.InlineConstraints.test_unproved_locked_bit64_uses_existing_carry_recipes)
- `p-locked-bits-kop-20261009/baseline-control.log`: AssertionError: 'lock;' unexpectedly found in '; ModuleID = \'/tmp/tmppba0e7co/input.ll\'\nsource_filename = "/tmp/tmppba0e7co/input.ll"\ntarget datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"\ntarget triple = "bpf"\n\ndefine i8 @update(ptr %memory, i64 %index) local_unnamed_addr {\n  %r = tail call i8 asm sideeffect "lock; btsq $2,$0", "=*m,={@ccc},r,*m,~{memory},~{flags}"(ptr elementtype(i64) %memory, i64 %index, ptr elementtype(i64) %memory) #0\n  ret i8 %r\n}\n\nattributes #0 = { nounwind }\n\n!ebpfos.koperation.bindings = !{!0}\n\n!0 = !{!"bit64", i32 101}\n'
- `p-locked-bits-kop-20261009/baseline-control.log`: FAILED (failures=1)
- `p-locked-bits-kop-20261009.tar.gz:artifact-counts`: regular_files=853
- `p-locked-bits-kop-20261009.tar.gz:artifact-counts`: member_bytes=12660848
- `p-locked-bits-kop-20261009.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=3

The extract contains 42,284 observation/field/table rows from 22 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 853 regular files and read 52 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [p-locked-bits-kop-20261009.tar.gz.001.csv](p-locked-bits-kop-20261009.tar.gz.001.csv), [p-locked-bits-kop-20261009.tar.gz.002.csv](p-locked-bits-kop-20261009.tar.gz.002.csv), [p-locked-bits-kop-20261009.tar.gz.003.csv](p-locked-bits-kop-20261009.tar.gz.003.csv), [p-locked-bits-kop-20261009.tar.gz.004.csv](p-locked-bits-kop-20261009.tar.gz.004.csv), [p-locked-bits-kop-20261009.tar.gz.005.csv](p-locked-bits-kop-20261009.tar.gz.005.csv).
