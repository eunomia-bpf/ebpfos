# p-segment-read-20261011

Recorded 2026-10-10 from `results/p-segment-read-20261011`. Run date 2026-10-11 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is p segment read 20261011. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-segment-read-20261011/kernel-build.log`: 294 | st  a168t | i#c  d_e_failnwea y_s__aicnqluiinree sc_lcatsxs__l#o#c_kn(a.m.e.#)# __t_ cctlxa_sbs_t#f#__ancaqmuei#r#eesx(t_#_#V_Ac_oAnRsGtSr_u_c)t
- `p-segment-read-20261011/kernel-build.log`: 500 | sta  t168 | i#c  d_e_failnwea y_s__aicnqIn file included from lu/workspaces/repository/.build/p-segment-read-20261011/kernel-source/mm/oom_kill.c:ii21:
- `p-segment-read-20261011/generate.log`: opt-18: unknown pass name 'p-x86-emit-koperation-data'
- `p-segment-read-20261011/host-controls.log`: FAIL: test_reads_clear_high_half_and_keep_carry (__main__.SelectorRead.test_reads_clear_high_half_and_keep_carry) (segment='gs')
- `p-segment-read-20261011/host-controls.log`: AssertionError: ' asm ' unexpectedly found in '; ModuleID = \'/tmp/tmp75t4_kly/input.ll\'\nsource_filename = "/tmp/tmp75t4_kly/input.ll"\ntarget datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"\ntarget triple = "bpf"\n\ndefine { i64, i8 } @read(i64 %previous) local_unnamed_addr {\n  %1 = tail call i64 asm sideeffect ".byte 0xb7,0x3a,0x06,0x00,0x00,0x00,0x00,0x00\\0A.byte 0x85,0x40,0x00,0x00,0x6a,0x00,0x00,0x00", "={r0},~{r1},~{r2},~{r3},~{r4},~{r5},~{memory}"() #0, !ebpfos.koperation.func !6\n  %2 = and i64 %1, 4294967295\n  %3 = insertvalue { i64, i8 } poison, i64 %2, 0\n  %4 = insertvalue { i64, i8 } %3, i8 1, 1\n  ret { i
- `p-segment-read-20261011/host-controls.log`: FAILED (failures=6)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 63 regular files and read 25 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-segment-read-20261011.001.csv](p-segment-read-20261011.001.csv).
