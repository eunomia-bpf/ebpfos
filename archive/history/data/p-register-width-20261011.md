# p-register-width-20261011

Recorded 2026-10-10 from `results/p-register-width-20261011`. Run date 2026-10-11 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is p register width 20261011. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-register-width-20261011/initial-baseline-controls.log`: FAIL: test_unbound_input_high_bits_stay_unbound (__main__.RegisterWidths.test_unbound_input_high_bits_stay_unbound) (constraint='r', body='movq ${1:q},$0')
- `p-register-width-20261011/initial-baseline-controls.log`: AssertionError: ' asm ' not found in '; ModuleID = \'/tmp/tmppr7wslzi/input.ll\'\nsource_filename = "/tmp/tmppr7wslzi/input.ll"\ntarget datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"\ntarget triple = "bpf"\n\ndefine i64 @probe(i32 %input) {\n  %1 = zext i32 %input to i64\n  ret i64 %1\n}\n'
- `p-register-width-20261011/dependencies.txt`: x86_ir_pass.o: tools/componentizer/plan/x86_ir_pass.cpp \
- `p-register-width-20261011/dependencies.txt`: /usr/lib/llvm-18/include/llvm/Support/Error.h \
- `p-register-width-20261011/dependencies.txt`: /usr/lib/llvm-18/include/llvm-c/Error.h \
- `p-register-width-20261011/initial-baseline-controls-final.log`: FAIL: test_unbound_input_high_bits_stay_unbound (__main__.RegisterWidths.test_unbound_input_high_bits_stay_unbound) (constraint='q', body='movl $1,${0:k}; xorq ${1:q},$0')
- `p-register-width-20261011/initial-baseline-controls-final.log`: AssertionError: ' asm ' not found in '; ModuleID = \'/tmp/tmp7xuxzxby/input.ll\'\nsource_filename = "/tmp/tmp7xuxzxby/input.ll"\ntarget datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"\ntarget triple = "bpf"\n\ndefine i64 @probe(i32 %input) {\n  %1 = zext i32 %input to i64\n  %2 = zext i32 %input to i64\n  %3 = xor i64 %1, %2\n  ret i64 %3\n}\n'
- `p-register-width-20261011/initial-baseline-controls-final.log`: FAILED (failures=6)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 97 regular files and read 12 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-register-width-20261011.001.csv](p-register-width-20261011.001.csv).
