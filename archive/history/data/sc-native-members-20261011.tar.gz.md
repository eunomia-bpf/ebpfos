# sc-native-members-20261011.tar.gz

Recorded 2026-10-10 from `results/sc-native-members-20261011.tar.gz`. Run date 2026-10-11 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/FROZEN-FIELD-OFFSETS-20261011.md](../../archive/experiments/sc-static-calls/FROZEN-FIELD-OFFSETS-20261011.md):

> Key CSV. Raw frozen sources, logs and
> scoped queries: `results/sc-native-members-20261011/`, compressed after
> publication to `results/sc-native-members-20261011.tar.gz`. LLVM/Clang 18.1.3;
> canonical IR/BTF and prepared inputs read in place. No full run or new closure
> fixture; native/eBPF differential execution remains pending.

Recorded command/input/tool observations:

- `sc-native-members-20261011/static-controls/__SCK__open-rejection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-native-members-20261011/candidate.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-native-members-20261011/static-controls/lowered.bc -disable-output
- `sc-native-members-20261011/static-controls/__SCK__sample-rejection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-native-members-20261011/candidate.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-native-members-20261011/static-controls/lowered.bc -disable-output
- `sc-native-members-20261011/static-controls/field-selection-rejection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-native-members-20261011/candidate.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-native-members-20261011/static-controls/fields-lowered.bc -disable-output

Observed results (source statements, including failed attempts):

- `sc-native-members-20261011/baseline-controls-exit.json`: expected_failure=frozen poison selector supplied a finite native field set
- `sc-native-members-20261011/candidate/tools/componentizer/BTF-TYPES.md`: and tags, a skipped ABI mismatch, and repeated-pass idempotence:
- `sc-native-members-20261011/README.txt`: candidate/tools/componentizer/static_calls/pass.cpp -o candidate.so
- `sc-native-members-20261011/README.txt`: Every queried body is LLVM verified and its printed instructions unchanged.
- `sc-native-members-20261011/archive-manifest.json`: candidate/tools/componentizer/abi_debug_pass.cpp=e109caa7b3522d3592ec19eb03b1332ca263078767b4ddc9714bdf82d86c6bb7
- `sc-native-members-20261011/static-controls.log`: Registration descriptor/object reads retain paired probes and residual writes; all mutable sets stay open: pass
- `sc-native-members-20261011/static-controls.log`: Static update uses copied source field effects; unknown writers remain open: pass
- `sc-native-members-20261011/static-controls.log`: Nested record/union initializer leaves and nested source stores retained: pass

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 2,045 regular files and read 204 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- sc-native-members-20261011/candidate/tools/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review
- sc-native-members-20261011/candidate/tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [sc-native-members-20261011.tar.gz.001.csv](sc-native-members-20261011.tar.gz.001.csv), [sc-native-members-20261011.tar.gz.002.csv](sc-native-members-20261011.tar.gz.002.csv), [sc-native-members-20261011.tar.gz.003.csv](sc-native-members-20261011.tar.gz.003.csv), [sc-native-members-20261011.tar.gz.004.csv](sc-native-members-20261011.tar.gz.004.csv), [sc-native-members-20261011.tar.gz.005.csv](sc-native-members-20261011.tar.gz.005.csv), [sc-native-members-20261011.tar.gz.006.csv](sc-native-members-20261011.tar.gz.006.csv), [sc-native-members-20261011.tar.gz.007.csv](sc-native-members-20261011.tar.gz.007.csv), [sc-native-members-20261011.tar.gz.008.csv](sc-native-members-20261011.tar.gz.008.csv), [sc-native-members-20261011.tar.gz.009.csv](sc-native-members-20261011.tar.gz.009.csv), [sc-native-members-20261011.tar.gz.010.csv](sc-native-members-20261011.tar.gz.010.csv), [sc-native-members-20261011.tar.gz.011.csv](sc-native-members-20261011.tar.gz.011.csv).
