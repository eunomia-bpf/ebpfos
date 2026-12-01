# p-register-width-20261011.tar.gz

Recorded 2026-10-10 from `results/p-register-width-20261011.tar.gz`. Run date 2026-10-11 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/BATCH.md](../../../experiments/p-asm-files/BATCH.md):

> Register-width CSV, raw
> `results/p-register-width-20261011.tar.gz`: LLVM 18.1.3; two frozen compiler
> snapshots differ only in `asm_lifter.h`. The old fast path turned an i32
> constraint read through `${1:q}` into an unjustified zero extension. The
> repair defers unknown high bits to the common MC state; decoded definitions
> still establish them. Six baseline controls fail, all four candidate host
> methods pass. Raw retains the initial test's incorrect SSA-name assertion
> and its correction. The valid family remains byte-identical, passes its
> independent value checks and admits with 57 processed instructions on WK's
> configured L1 image `094d11884`, limits unchanged. Native Linux #10 and BPF
> Linux #1 ran separately. Unbound-high controls are compiler refusals, not
> executed differential cases. No original body or whole-image batch ran;
> WK alone supplies any image delta. The core context failures remain open.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-register-width-20261011/baseline-controls.log`: FAIL: test_unbound_input_high_bits_stay_unbound (__main__.RegisterWidths.test_unbound_input_high_bits_stay_unbound) (constraint='r', body='movq ${1:q},$0')
- `p-register-width-20261011/baseline-controls.log`: AssertionError: ' asm ' not found in '; ModuleID = \'/tmp/tmpt_3j3pk2/input.ll\'\nsource_filename = "/tmp/tmpt_3j3pk2/input.ll"\ntarget datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"\ntarget triple = "bpf"\n\ndefine i64 @probe(i32 %input) {\n  %1 = zext i32 %input to i64\n  ret i64 %1\n}\n'
- `p-register-width-20261011/differential/admission-verifier.log`: processed 57 insns (limit 1000000) max_states_per_insn 0 total_states 3 peak_states 3 mark_read 0
- `p-register-width-20261011/differential/bpf-verifier.log`: processed 57 insns (limit 1000000) max_states_per_insn 0 total_states 3 peak_states 3 mark_read 0
- `p-register-width-20261011/dependencies.txt`: x86_ir_pass.o: tools/componentizer/plan/x86_ir_pass.cpp \
- `p-register-width-20261011/initial-baseline-controls-final.log`: FAIL: test_unbound_input_high_bits_stay_unbound (__main__.RegisterWidths.test_unbound_input_high_bits_stay_unbound) (constraint='q', body='movl $1,${0:k}; xorq ${1:q},$0')
- `p-register-width-20261011/initial-baseline-controls-final.log`: AssertionError: ' asm ' not found in '; ModuleID = \'/tmp/tmp7xuxzxby/input.ll\'\nsource_filename = "/tmp/tmp7xuxzxby/input.ll"\ntarget datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"\ntarget triple = "bpf"\n\ndefine i64 @probe(i32 %input) {\n  %1 = zext i32 %input to i64\n  %2 = zext i32 %input to i64\n  %3 = xor i64 %1, %2\n  ret i64 %3\n}\n'
- `p-register-width-20261011/initial-baseline-controls-final.log`: FAILED (failures=6)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 128 regular files and read 36 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-register-width-20261011.tar.gz.001.csv](p-register-width-20261011.tar.gz.001.csv).
