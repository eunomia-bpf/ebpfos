# sc-pointer-freeze-20261011.tar.gz

Recorded 2026-10-10 from `results/sc-pointer-freeze-20261011.tar.gz`. Run date 2026-10-11 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/POINTER-FREEZES-20261011.md](../../archive/experiments/sc-static-calls/POINTER-FREEZES-20261011.md):

> Key CSV. Raw:
> `results/sc-pointer-freeze-20261011.tar.gz`, including frozen compiler sources,
> baseline refusal, corrected controls, scoped query and logs. LLVM/Clang
> 18.1.3; source baseline `0d4c1df1bc9e`. No whole-image run or execution.

Recorded command/input/tool observations:

- `sc-pointer-freeze-20261011/static-controls/registration-base-selection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-pointer-freeze-20261011/plugin.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-pointer-freeze-20261011/static-controls/registration-base-lowered.bc -disable-output
- `sc-pointer-freeze-20261011/static-controls/registration-registration_atomic_tp-selection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-pointer-freeze-20261011/plugin.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-pointer-freeze-20261011/static-controls/registration-registration_atomic_tp-lowered.bc -disable-output
- `sc-pointer-freeze-20261011/static-controls/__SCK__open-rejection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-pointer-freeze-20261011/plugin.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-pointer-freeze-20261011/static-controls/lowered.bc -disable-output

Observed results (source statements, including failed attempts):

- `sc-pointer-freeze-20261011/commands.json`: failed_attempts[0]=control-candidate.log: callback global mistakenly selected as positive data storage
- `sc-pointer-freeze-20261011/commands.json`: failed_attempts[1]=control-candidate-final.log: positive selector lacks defined-input contract
- `sc-pointer-freeze-20261011/control-baseline.log`: Native fixed-array elements and first flexible-tail element identify containers; bounds and nominal identity remain separate: pass
- `sc-pointer-freeze-20261011/control-baseline.log`: Lazy source definitions retain missing producer effects until their bodies are materialized: pass
- `sc-pointer-freeze-20261011/control-baseline.log`: Complete duplicate callback record graphs match across IDs and repeated arguments; changed fields, names, anonymous roots, qualifiers and declaration tags refuse: pass
- `sc-pointer-freeze-20261011/final/controls.log`: Frozen poison pointers and address bits retain open callable/key/object sets and storage obligations; defined selectors and actuals retain finite targets: pass
- `sc-pointer-freeze-20261011/own-paths.json`: tools/componentizer/static_calls/pass.cpp=d97db74bb452c2d93d7ae58d5b48e141956be21e703402346eea915b645a3fae
- `sc-pointer-freeze-20261011/own-paths.json`: archive/experiments/sc-static-calls/STATUS.md=183db345b5f9878f834ba88ee1baf3bde55e6bd774cece9e0b544e14f9534f09

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 3,330 regular files and read 358 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- sc-pointer-freeze-20261011/pointer-freezes-20261011.csv: no unambiguous named header; cells retained by position, column meanings need review
- sc-pointer-freeze-20261011/first-key-data-crlf.csv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [sc-pointer-freeze-20261011.tar.gz.001.csv](sc-pointer-freeze-20261011.tar.gz.001.csv), [sc-pointer-freeze-20261011.tar.gz.002.csv](sc-pointer-freeze-20261011.tar.gz.002.csv), [sc-pointer-freeze-20261011.tar.gz.003.csv](sc-pointer-freeze-20261011.tar.gz.003.csv), [sc-pointer-freeze-20261011.tar.gz.004.csv](sc-pointer-freeze-20261011.tar.gz.004.csv), [sc-pointer-freeze-20261011.tar.gz.005.csv](sc-pointer-freeze-20261011.tar.gz.005.csv), [sc-pointer-freeze-20261011.tar.gz.006.csv](sc-pointer-freeze-20261011.tar.gz.006.csv), [sc-pointer-freeze-20261011.tar.gz.007.csv](sc-pointer-freeze-20261011.tar.gz.007.csv), [sc-pointer-freeze-20261011.tar.gz.008.csv](sc-pointer-freeze-20261011.tar.gz.008.csv), [sc-pointer-freeze-20261011.tar.gz.009.csv](sc-pointer-freeze-20261011.tar.gz.009.csv), [sc-pointer-freeze-20261011.tar.gz.010.csv](sc-pointer-freeze-20261011.tar.gz.010.csv), [sc-pointer-freeze-20261011.tar.gz.011.csv](sc-pointer-freeze-20261011.tar.gz.011.csv), [sc-pointer-freeze-20261011.tar.gz.012.csv](sc-pointer-freeze-20261011.tar.gz.012.csv), [sc-pointer-freeze-20261011.tar.gz.013.csv](sc-pointer-freeze-20261011.tar.gz.013.csv), [sc-pointer-freeze-20261011.tar.gz.014.csv](sc-pointer-freeze-20261011.tar.gz.014.csv), [sc-pointer-freeze-20261011.tar.gz.015.csv](sc-pointer-freeze-20261011.tar.gz.015.csv), [sc-pointer-freeze-20261011.tar.gz.016.csv](sc-pointer-freeze-20261011.tar.gz.016.csv), [sc-pointer-freeze-20261011.tar.gz.017.csv](sc-pointer-freeze-20261011.tar.gz.017.csv).
