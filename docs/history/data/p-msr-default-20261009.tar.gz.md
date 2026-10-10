# p-msr-default-20261009.tar.gz

Recorded 2026-10-10 from `results/p-msr-default-20261009.tar.gz`. Run date 2026-10-09 (name); lane P; stored allocation 9,687,040 bytes.

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is p msr default 20261009. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `p-msr-default-20261009/family/bpf-kvm.log`: Booting from ROM...Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Fri Oct  9 23:17:10 UTC 2026
- `p-msr-default-20261009/family/native-kvm.log`: Booting from ROM...Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #2 SMP PREEMPT Fri Oct  9 23:44:09 UTC 2026

Observed results (source statements, including failed attempts):

- `p-msr-default-20261009/inline-baseline-host.log`: FAIL: test_gs_load_preserves_requested_memory_clobbers (__main__.InlineConstraints.test_gs_load_preserves_requested_memory_clobbers)
- `p-msr-default-20261009/inline-baseline-host.log`: AssertionError: 'movb %gs:' unexpectedly found in '; ModuleID = \'/tmp/tmpa84uw4zg/input.ll\'\nsource_filename = "/tmp/tmpa84uw4zg/input.ll"\ntarget datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"\ntarget triple = "bpf"\n\n@word = global i8 0, section ".data..percpu", align 8, !ebpfos.percpu.gs-only !0\n@__per_cpu_offset = constant [2 x i64] zeroinitializer\n\ndefine i8 @read() {\n  %value = call i8 asm sideeffect "movb %gs:$1,$0", "=r,*m,~{memory},~{flags}"(ptr elementtype(i8) @word)\n  ret i8 %value\n}\n\n!0 = !{}\n'
- `p-msr-default-20261009/family/bpf-kvm.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `p-msr-default-20261009/family/bpf-kvm.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `p-msr-default-20261009/family/bpf-verifier.log`: processed 522 insns (limit 1000000) max_states_per_insn 3 total_states 44 peak_states 44 mark_read 0
- `p-msr-default-20261009.tar.gz:artifact-counts`: regular_files=144
- `p-msr-default-20261009.tar.gz:artifact-counts`: member_bytes=122903483
- `p-msr-default-20261009.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=1

The extract contains 3,204 observation/field/table rows from 14 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 144 regular files and read 39 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [p-msr-default-20261009.tar.gz.001.csv](p-msr-default-20261009.tar.gz.001.csv).
