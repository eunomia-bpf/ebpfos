# p-ntstores-20261010

Recorded 2026-10-10 from `results/p-ntstores-20261010`. Run date 2026-10-10 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is p ntstores 20261010. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-ntstores-20261010/kernel-build.log`: 500 | sta  t301i | c# d_e_failnwea py_es_r_acquires(..i.n)l i        n_ce_p aucc lq*au*si)sr__eT#s)#_)_cntaxm_el#o#c_kt( _c_lVaAs_sA_R#G#S__n_a)m
- `p-ntstores-20261010/kernel-build.log`: 585   | 500# | dsetfine DEFINE_LOCK_GUARD_1_COND(X...) CONCATENaAtTiEc( D_E_FaIlNwEa_yLsO_CiKn_lGiUnAeR Dc_l1a_sCsO_N#D#__,n aCmOeU#N#T__tA RcGlSa(sXs)_)#(#X_)n
- `p-ntstores-20261010/kernel-build.log`: sta   t26i | c# d_e_failnwea yCsO_NiCnAlTiEnNeA TcEl(aas,s _b#)# __n_aCmOeN#C#A_Tt( ac,l abs)s
- `p-ntstores-20261010/mc-tests.log`: FAIL: test_widths_and_address_modes (__main__.Ntstore.test_widths_and_address_modes) (part='q', address='3($0)')
- `p-ntstores-20261010/mc-tests.log`: AssertionError: ' asm ' unexpectedly found in '; ModuleID = \'/tmp/tmp_6ayj96u/input.ll\'\nsource_filename = "/tmp/tmp_6ayj96u/input.ll"\ntarget datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"\ntarget triple = "bpf"\n\ndefine void @store(ptr %address, i64 %value) {\n  call void asm sideeffect "", "~{memory}"()\n  call void @p.inline.mc(ptr %address, i64 %value)\n  call void asm sideeffect "", "~{memory}"()\n  ret void\n}\n\n; Function Attrs: alwaysinline\ndefine private void @p.inline.mc(ptr %0, i64 %1) #0 {\nmachine.entry:\n  br label %pc.0\n\npc.0:                                             ; preds = %machine.entry\n  %2
- `p-ntstores-20261010/mc-tests.log`: FAILED (failures=5)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

The [CSV](p-ntstores-20261010.001.csv) records host compiler diagnostics for non-temporal store widths and address modes. The machine-code test rejected residual inline assembly containing memory barriers, and the kernel-build log contains interleaved diagnostics. These are failed host checks, with no guest outcome or successful stock admission established by this record.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 4 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [p-ntstores-20261010.001.csv](p-ntstores-20261010.001.csv).
