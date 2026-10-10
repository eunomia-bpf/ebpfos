# p-combined-cr3-20261010

Recorded 2026-10-10 from `results/p-combined-cr3-20261010`. Run date 2026-10-10 (name); lane P. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is p combined cr3 20261010. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-combined-cr3-20261010/controls.log`: FAIL: test_other_sources_writes_and_extra_instructions_remain_open (__main__.ReloadPair.test_other_sources_writes_and_extra_instructions_remain_open) (body='mov %cr3,%rax;mov %rax,%cr3\\0A.pushsection __ex_table,\\22a\\22\\0A.long 0,0,1\\0A.popsection')
- `p-combined-cr3-20261010/controls.log`: AssertionError: '!ebpfos.koperation.func !' unexpectedly found in '; ModuleID = \'/tmp/tmpy3kcwt6d/input.ll\'\nsource_filename = "/tmp/tmpy3kcwt6d/input.ll"\ntarget datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"\ntarget triple = "bpf"\n\ndefine i64 @probe() {\n  %1 = call i64 asm sideeffect ".byte 0xb7,0x35,0x06,0x00,0x00,0x00,0x00,0x00\\0A.byte 0x85,0x40,0x00,0x00,0x65,0x00,0x00,0x00", "={r0},~{r1},~{r2},~{r3},~{r4},~{r5},~{memory}"(), !ebpfos.koperation.func !1\n  ret i64 0\n}\n\n!ebpfos.koperation.bindings = !{!0}\n\n!0 = !{!"reload_cr3", i32 101}\n!1 = !{i32 101}\n'
- `p-combined-cr3-20261010/controls.log`: FAILED (failures=1)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 10 regular files and read 7 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [p-combined-cr3-20261010.001.csv](p-combined-cr3-20261010.001.csv).
