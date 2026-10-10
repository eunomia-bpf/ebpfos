# sc-merge-dispatch-20261010.tar.gz

Recorded 2026-10-10 from `results/sc-merge-dispatch-20261010.tar.gz`. Run date 2026-10-10 (name); lane SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/sc-static-calls/MERGE-DISPATCH-20261010.md](../../../experiments/sc-static-calls/MERGE-DISPATCH-20261010.md):

> LLVM 18.1.3; the committed lowerer is compared against the new rule using
> existing source controls, with unchanged discovery. The existing indirect-call
> compiler suite passes; BPF code generation emits **366 instructions, zero
> CALLX opcodes** for the existing compatible control module. This is a host
> code-generation check, without stock admission or execution. No canonical image pass,
> new closure fixture or KVM run. Acceptance awaits WK's next snapshot and a
> differential execution; no admission gain is predicted here.
>
> Key data. Raw:
> `results/sc-merge-dispatch-20261010.tar.gz` (paired control reports, compiler
> logs, source controls, baseline lowerer, commands and scoped checks).

Recorded command/input/tool observations:

- `sc-merge-dispatch-20261010/compiler.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `sc-merge-dispatch-20261010/compiler-controls/argument_taken_fixture-bindings.json`: callback_refusals[0].reason=callback_prototype_mismatch
- `sc-merge-dispatch-20261010/control-build-first.log`: /workspaces/repository/tools/componentizer/indirect_calls/test_read_residences.cpp:85:15: error: non-const lvalue reference to type 'llvm::MDNode *' cannot bind to a temporary of type 'llvm::MDNode *'
- `sc-merge-dispatch-20261010/paired-checks.json`: rows[0].newly_admitted=unmeasured
- `sc-merge-dispatch-20261010/paired-checks.json`: rows[1].newly_admitted=unmeasured
- `sc-merge-dispatch-20261010/paired-checks.json`: rows[2].newly_admitted=unmeasured
- `sc-merge-dispatch-20261010/suite.log`: Read-only discovery; nominal fields; two/single target sets; null; open parameter and erased-store refusals: pass
- `sc-merge-dispatch-20261010/suite.log`: Direct dispatch/singleton; both target closures; singleton preserves address observation; open writes refused: pass
- `sc-merge-dispatch-20261010/mismatch.log`: {"dispatch_lowered":false,"fields":2,"mode":"mismatch","nominal_authority_unchanged":true,"overrun_refused":true,"prototype_refused":true,"raw_observer_refused":false,"targets":1,"unknown_input_refused":true}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 298 regular files and read 116 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- sc-merge-dispatch-20261010/key-data.csv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [sc-merge-dispatch-20261010.tar.gz.001.csv](sc-merge-dispatch-20261010.tar.gz.001.csv), [sc-merge-dispatch-20261010.tar.gz.002.csv](sc-merge-dispatch-20261010.tar.gz.002.csv), [sc-merge-dispatch-20261010.tar.gz.003.csv](sc-merge-dispatch-20261010.tar.gz.003.csv), [sc-merge-dispatch-20261010.tar.gz.004.csv](sc-merge-dispatch-20261010.tar.gz.004.csv).
