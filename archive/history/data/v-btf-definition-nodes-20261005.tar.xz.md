# v-btf-definition-nodes-20261005.tar.xz

Recorded 2026-10-10 from `results/v-btf-definition-nodes-20261005.tar.xz`. Run date 2026-10-05 (name); workstream V; stored allocation 57,954,304 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Raw: `results/v-btf-definition-nodes-20261005.tar.xz`, with compiler sources,
> plugins, source units, final object arms, complete 1,028-row comparison,
> fixture evidence, tests, setup failures, audits and both guest wire logs.
> The archive is integrity/hash checked before expanded evidence and owned
> build intermediates are removed.

Recorded command/input/tool observations:

- `results/v-btf-definition-nodes-20261005/candidate-setup-failure/13604-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/v-btf-definition-nodes-20261005/merged-source/route_publish.so -passes=ebpfos-route-publish-entry,verify /workspaces/repository/.build/v-btf-definition-nodes/candidate/functions/13604/entry.bc -o /workspaces/repository/.build/v-btf-definition-nodes/candidate/functions/13604/entry-0.bc
- `results/v-btf-definition-nodes-20261005/candidate-setup-failure/13438-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/v-btf-definition-nodes-20261005/merged-source/route_publish.so -passes=ebpfos-route-publish-entry,verify /workspaces/repository/.build/v-btf-definition-nodes/candidate/functions/13438/entry.bc -o /workspaces/repository/.build/v-btf-definition-nodes/candidate/functions/13438/entry-0.bc
- `results/v-btf-definition-nodes-20261005/candidate-setup-failure/13436-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/v-btf-definition-nodes-20261005/merged-source/route_publish.so -passes=ebpfos-route-publish-entry,verify /workspaces/repository/.build/v-btf-definition-nodes/candidate/functions/13436/entry.bc -o /workspaces/repository/.build/v-btf-definition-nodes/candidate/functions/13436/entry-0.bc

Observed results (source statements, including failed attempts):

- `results/v-btf-definition-nodes-20261005/regression-control-final.log`: RuntimeError: forward_parameter: parameter 1 debug variable disagrees with recovered prototype
- `results/v-btf-definition-nodes-20261005/candidate-setup-failure/12098-10.log`: LLVM ERROR: Could not load library '/workspaces/repository/results/v-btf-definition-nodes-20261005/control-source/route_publish.so': /workspaces/repository/results/v-btf-definition-nodes-20261005/control-source/route_publish.so: cannot open shared object file: No such file or directory
- `results/v-btf-definition-nodes-20261005/control-used-functions.tsv`: rows=1028
- `results/v-btf-definition-nodes-20261005/control-used-functions.tsv`: numeric.internal_calls.count=1028
- `results/v-btf-definition-nodes-20261005/control-used-functions.tsv`: numeric.donor_calls.count=1028
- `v-btf-definition-nodes-20261005.tar.xz:artifact-counts`: member_bytes=274799940
- `v-btf-definition-nodes-20261005.tar.xz:artifact-counts`: elf_headers.class_2_machine_62_type_3=22
- `v-btf-definition-nodes-20261005.tar.xz:artifact-counts`: elf_headers.class_2_machine_247_type_1=299

The extract contains 92,754 observation/field/table rows from 1110 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 22,083 regular files and read 11,302 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [v-btf-definition-nodes-20261005.tar.xz.001.csv](v-btf-definition-nodes-20261005.tar.xz.001.csv), [v-btf-definition-nodes-20261005.tar.xz.002.csv](v-btf-definition-nodes-20261005.tar.xz.002.csv), [v-btf-definition-nodes-20261005.tar.xz.003.csv](v-btf-definition-nodes-20261005.tar.xz.003.csv), [v-btf-definition-nodes-20261005.tar.xz.004.csv](v-btf-definition-nodes-20261005.tar.xz.004.csv), [v-btf-definition-nodes-20261005.tar.xz.005.csv](v-btf-definition-nodes-20261005.tar.xz.005.csv), [v-btf-definition-nodes-20261005.tar.xz.006.csv](v-btf-definition-nodes-20261005.tar.xz.006.csv), [v-btf-definition-nodes-20261005.tar.xz.007.csv](v-btf-definition-nodes-20261005.tar.xz.007.csv), [v-btf-definition-nodes-20261005.tar.xz.008.csv](v-btf-definition-nodes-20261005.tar.xz.008.csv), [v-btf-definition-nodes-20261005.tar.xz.009.csv](v-btf-definition-nodes-20261005.tar.xz.009.csv), [v-btf-definition-nodes-20261005.tar.xz.010.csv](v-btf-definition-nodes-20261005.tar.xz.010.csv), [v-btf-definition-nodes-20261005.tar.xz.011.csv](v-btf-definition-nodes-20261005.tar.xz.011.csv), [v-btf-definition-nodes-20261005.tar.xz.012.csv](v-btf-definition-nodes-20261005.tar.xz.012.csv), [v-btf-definition-nodes-20261005.tar.xz.013.csv](v-btf-definition-nodes-20261005.tar.xz.013.csv), [v-btf-definition-nodes-20261005.tar.xz.014.csv](v-btf-definition-nodes-20261005.tar.xz.014.csv).
