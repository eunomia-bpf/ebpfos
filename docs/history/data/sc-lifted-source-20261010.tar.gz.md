# sc-lifted-source-20261010.tar.gz

Recorded 2026-10-10 from `results/sc-lifted-source-20261010.tar.gz`. Run date 2026-10-10 (name); lane SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/sc-static-calls/PRIVATE-WRITER-EFFECTS-20261010.md](../../../experiments/sc-static-calls/PRIVATE-WRITER-EFFECTS-20261010.md):

> CSV. Raw:
> `results/sc-lifted-source-20261010.tar.gz` (selected source queries,
> before/after compiler sources, actual tools, compiler controls, failed build,
> commands and extraction script). No canonical IR, BTF or image was copied.

Recorded command/input/tool observations:

- `sc-lifted-source-20261010/static-controls/registration-base-selection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/sc-lifted-source-20261010/static-calls.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-lifted-source-20261010/static-controls/registration-base-lowered.bc -disable-output
- `sc-lifted-source-20261010/static-controls/registration-registration_atomic_tp-selection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/sc-lifted-source-20261010/static-calls.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-lifted-source-20261010/static-controls/registration-registration_atomic_tp-lowered.bc -disable-output
- `sc-lifted-source-20261010/static-controls/__SCK__open-rejection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/sc-lifted-source-20261010/static-calls.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-lifted-source-20261010/static-controls/lowered.bc -disable-output

Observed results (source statements, including failed attempts):

- `sc-lifted-source-20261010/commands.json`: controls_exit_codes.final_read_residences_mismatch=0
- `sc-lifted-source-20261010/indirect-controls.log`: {"bounded_private_writer_variants":12,"dispatch_lowered":false,"fields":2,"mode":"mismatch","nominal_authority_unchanged":true,"overrun_refused":true,"prototype_refused":true,"raw_observer_refused":false,"targets":1,"unknown_input_refused":true}
- `sc-lifted-source-20261010/indirect-controls.log`: MC callback memory effects: scalar and bit-string footprints, per-CPU operands, changed/indexed refusals and existing controls pass
- `sc-lifted-source-20261010/indirect-controls.log`: Native fixed-array elements and first flexible-tail element identify containers; bounds and nominal identity remain separate: pass
- `sc-lifted-source-20261010/build-after.log`: results/sc-lifted-source-20261010/source-after/static_calls/indirect_calls.h:1593:47: error: return type 'size_type' (aka 'unsigned long') must match previous return type 'bool' when lambda expression has unspecified explicit return type
- `sc-lifted-source-20261010/build-after.log`: results/sc-lifted-source-20261010/source-after/static_calls/indirect_calls.h:1588:34: error: no viable conversion from '(lambda at results/sc-lifted-source-20261010/source-after/static_calls/indirect_calls.h:1588:41)' to 'std::function<bool (Value *)>'
- `sc-lifted-source-20261010/build-after.log`: /usr/bin/../lib/gcc/x86_64-linux-gnu/13/../../../../include/c++/13/bits/std_function.h:435:2: note: candidate template ignored: requirement '_Callable<(lambda at results/sc-lifted-source-20261010/source-after/static_calls/indirect_calls.h:1588:41), (lambda at results/sc-lifted-source-20261010/source-after/static_calls/indirect_calls.h:1588:41), std::__invoke_result<(lambda at results/sc-lifted-source-20261010/source-after/static_calls/indirect_calls.h:1588:41) &, llvm::Value *>>::value' was not satisfied [with _Functor = (lambda at results/sc-lifted-source-20261010/source-after/static_calls/indirect_calls.h:1588:41)]

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1,844 regular files and read 224 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- sc-lifted-source-20261010/source-after/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- sc-lifted-source-20261010/source-after/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review
- sc-lifted-source-20261010/key-data.csv: no unambiguous named header; cells retained by position, column meanings need review
- sc-lifted-source-20261010/key-data-crlf.csv: no unambiguous named header; cells retained by position, column meanings need review
- sc-lifted-source-20261010/source-before/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- sc-lifted-source-20261010/source-before/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [sc-lifted-source-20261010.tar.gz.001.csv](sc-lifted-source-20261010.tar.gz.001.csv), [sc-lifted-source-20261010.tar.gz.002.csv](sc-lifted-source-20261010.tar.gz.002.csv), [sc-lifted-source-20261010.tar.gz.003.csv](sc-lifted-source-20261010.tar.gz.003.csv), [sc-lifted-source-20261010.tar.gz.004.csv](sc-lifted-source-20261010.tar.gz.004.csv), [sc-lifted-source-20261010.tar.gz.005.csv](sc-lifted-source-20261010.tar.gz.005.csv), [sc-lifted-source-20261010.tar.gz.006.csv](sc-lifted-source-20261010.tar.gz.006.csv), [sc-lifted-source-20261010.tar.gz.007.csv](sc-lifted-source-20261010.tar.gz.007.csv), [sc-lifted-source-20261010.tar.gz.008.csv](sc-lifted-source-20261010.tar.gz.008.csv), [sc-lifted-source-20261010.tar.gz.009.csv](sc-lifted-source-20261010.tar.gz.009.csv), [sc-lifted-source-20261010.tar.gz.010.csv](sc-lifted-source-20261010.tar.gz.010.csv), [sc-lifted-source-20261010.tar.gz.011.csv](sc-lifted-source-20261010.tar.gz.011.csv).
