# sc-cpu-read-effects-20261011.tar.gz

Recorded 2026-10-10 from `results/sc-cpu-read-effects-20261011.tar.gz`. Run date 2026-10-11 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/CPU-READ-STAGE-20261011.md](../../archive/experiments/sc-static-calls/CPU-READ-STAGE-20261011.md):

> Stage counts. Raw
> `results/sc-cpu-read-effects-20261011/`, compressed after publication as
> `results/sc-cpu-read-effects-20261011.tar.gz`, retains the withheld C++ patch,
> frozen compiler variants, derived five-body inputs, commands, paired JSON/IR
> and passing/failed controls. Inputs reference canonical IR/BTF and WK images
> in place; hashes remain unchanged. Initial controls exposed an incorrect
> aggregate cast on an argument-free emitter result; a diagnostic also needed
> `Module.h`. Both failed attempts and corrected checks are retained.

Recorded command/input/tool observations:

- `sc-cpu-read-effects-20261011/static-controls/registration-base-selection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-cpu-read-effects-20261011/candidate-static.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-cpu-read-effects-20261011/static-controls/registration-base-lowered.bc -disable-output
- `sc-cpu-read-effects-20261011/static-controls/registration-registration_atomic_tp-selection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-cpu-read-effects-20261011/candidate-static.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-cpu-read-effects-20261011/static-controls/registration-registration_atomic_tp-lowered.bc -disable-output
- `sc-cpu-read-effects-20261011/static-controls/__SCK__open-rejection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-cpu-read-effects-20261011/candidate-static.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-cpu-read-effects-20261011/static-controls/lowered.bc -disable-output

Observed results (source statements, including failed attempts):

- `sc-cpu-read-effects-20261011/indirect-controls.log`: object-types: /usr/lib/llvm-18/include/llvm/Support/Casting.h:578: decltype(auto) llvm::cast(From *) [To = llvm::ExtractValueInst, From = llvm::Value]: Assertion `isa<To>(Val) && "cast<Ty>() argument of incompatible type!"' failed.
- `sc-cpu-read-effects-20261011/indirect-controls.log`: subprocess.CalledProcessError: Command '['/workspaces/repository/results/sc-cpu-read-effects-20261011/indirect-controls/object-types', '/workspaces/repository/results/sc-cpu-read-effects-20261011/indirect-controls/fixture.bc', '/workspaces/repository/results/sc-cpu-read-effects-20261011/indirect-controls/fixture.o']' died with <Signals.SIGABRT: 6>.
- `sc-cpu-read-effects-20261011/indirect-controls.log`: MC callback memory effects: scalar and bit-string footprints, per-CPU operands, changed/indexed refusals and existing controls pass
- `sc-cpu-read-effects-20261011/indirect-controls.log`: Native fixed-array elements and first flexible-tail element identify containers; bounds and nominal identity remain separate: pass
- `sc-cpu-read-effects-20261011/archive-verification.txt`: First archive: 81907467 bytes. Random-access verification enumerated all tar members then extracted in sorted manifest order; interrupted without a verdict. Own verification PID 3930082, parent 3930046, checked before SIGTERM.
- `sc-cpu-read-effects-20261011/archive-verification.txt`: Streaming verification: mode r|gz; 3499 regular files, two directory symlinks; every recorded file hash/link target and complete member coverage passed in 1.702 seconds.
- `sc-cpu-read-effects-20261011/archive-verification.txt`: The final archive additionally retains this observation, streaming verifier source and the clarified published analysis; it is verified again before retirement.

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 3,501 regular files and read 291 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- sc-cpu-read-effects-20261011/tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- sc-cpu-read-effects-20261011/tools/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review
- sc-cpu-read-effects-20261011/key.csv: no unambiguous named header; cells retained by position, column meanings need review
- sc-cpu-read-effects-20261011/final-source/tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- sc-cpu-read-effects-20261011/final-source/tools/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review
- sc-cpu-read-effects-20261011/candidate/tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- sc-cpu-read-effects-20261011/candidate/tools/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review
- sc-cpu-read-effects-20261011/scalar-source/tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review

9 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [sc-cpu-read-effects-20261011.tar.gz.001.csv](sc-cpu-read-effects-20261011.tar.gz.001.csv), [sc-cpu-read-effects-20261011.tar.gz.002.csv](sc-cpu-read-effects-20261011.tar.gz.002.csv), [sc-cpu-read-effects-20261011.tar.gz.003.csv](sc-cpu-read-effects-20261011.tar.gz.003.csv), [sc-cpu-read-effects-20261011.tar.gz.004.csv](sc-cpu-read-effects-20261011.tar.gz.004.csv), [sc-cpu-read-effects-20261011.tar.gz.005.csv](sc-cpu-read-effects-20261011.tar.gz.005.csv), [sc-cpu-read-effects-20261011.tar.gz.006.csv](sc-cpu-read-effects-20261011.tar.gz.006.csv), [sc-cpu-read-effects-20261011.tar.gz.007.csv](sc-cpu-read-effects-20261011.tar.gz.007.csv), [sc-cpu-read-effects-20261011.tar.gz.008.csv](sc-cpu-read-effects-20261011.tar.gz.008.csv), [sc-cpu-read-effects-20261011.tar.gz.009.csv](sc-cpu-read-effects-20261011.tar.gz.009.csv), [sc-cpu-read-effects-20261011.tar.gz.010.csv](sc-cpu-read-effects-20261011.tar.gz.010.csv), [sc-cpu-read-effects-20261011.tar.gz.011.csv](sc-cpu-read-effects-20261011.tar.gz.011.csv), [sc-cpu-read-effects-20261011.tar.gz.012.csv](sc-cpu-read-effects-20261011.tar.gz.012.csv), [sc-cpu-read-effects-20261011.tar.gz.013.csv](sc-cpu-read-effects-20261011.tar.gz.013.csv), [sc-cpu-read-effects-20261011.tar.gz.014.csv](sc-cpu-read-effects-20261011.tar.gz.014.csv), [sc-cpu-read-effects-20261011.tar.gz.015.csv](sc-cpu-read-effects-20261011.tar.gz.015.csv), [sc-cpu-read-effects-20261011.tar.gz.016.csv](sc-cpu-read-effects-20261011.tar.gz.016.csv), [sc-cpu-read-effects-20261011.tar.gz.017.csv](sc-cpu-read-effects-20261011.tar.gz.017.csv), [sc-cpu-read-effects-20261011.tar.gz.018.csv](sc-cpu-read-effects-20261011.tar.gz.018.csv).
