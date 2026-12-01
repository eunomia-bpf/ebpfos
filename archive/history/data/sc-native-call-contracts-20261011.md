# sc-native-call-contracts-20261011

Recorded 2026-10-10 from `results/sc-native-call-contracts-20261011`. Run date 2026-10-11 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is sc native call contracts 20261011. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `sc-native-call-contracts-20261011/commands.txt`: Build baseline and candidate query with clang++ -O1, llvm-config core analysis passes transformutils irreader mc mcparser x86, libbpf.so.1 elf z. Run each on inputs.json canonical IR/BTF and functions.txt (only four bodies materialized). Build candidate plugin using frozen final-source/tools/componentizer/static_calls/build.sh. Run frozen existing static_calls/test.py and indirect_calls/test.py. No KVM or whole-image batch.

Observed results (source statements, including failed attempts):

- `sc-native-call-contracts-20261011/baseline-build.log`: results/sc-native-call-contracts-20261011/source/kernel/tools/lib/bpf/libbpf_common.h:13:10: fatal error: 'libbpf_version.h' file not found
- `sc-native-call-contracts-20261011/candidate-build.log`: results/sc-native-call-contracts-20261011/final-source/kernel/tools/lib/bpf/libbpf_common.h:13:10: fatal error: 'libbpf_version.h' file not found
- `sc-native-call-contracts-20261011/baseline-build.log`: In file included from results/sc-native-call-contracts-20261011/source/tools/componentizer/static_calls/pass.cpp:3:
- `sc-native-call-contracts-20261011/baseline-build.log`: 1 error generated.
- `sc-native-call-contracts-20261011/final-source/tools/componentizer/migrate/README.md`: match 768 cases per caller, including complete post-states and invalid requests.
- `sc-native-call-contracts-20261011/final-source/tools/componentizer/migrate/README.md`: reverse projections,224 invalid extent/null/overlap requests and80
- `sc-native-call-contracts-20261011/final-source/tools/componentizer/migrate/README.md`: invalid requests with unchanged target. The report independently reconstructs

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1,497 regular files and read 28 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- sc-native-call-contracts-20261011/graph.csv: no unambiguous named header; cells retained by position, column meanings need review
- sc-native-call-contracts-20261011/final-source/tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- sc-native-call-contracts-20261011/final-source/tools/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [sc-native-call-contracts-20261011.001.csv](sc-native-call-contracts-20261011.001.csv), [sc-native-call-contracts-20261011.002.csv](sc-native-call-contracts-20261011.002.csv).
