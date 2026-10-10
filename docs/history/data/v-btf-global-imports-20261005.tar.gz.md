# v-btf-global-imports-20261005.tar.gz

Recorded 2026-10-10 from `results/v-btf-global-imports-20261005.tar.gz`. Run date 2026-10-05 (name); lane V; stored allocation 297,971,712 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Raw evidence: `results/v-btf-global-imports-20261005.tar.gz`
> (297,966,459 bytes; SHA-256
> `66747a37a657abf40d3d6169567951494bda7a024af29e5f412c921e24cbe39f`),
> including final
> objects, all compiler failures, frozen C++ producers, test results, complete
> comparison, stock-load wire/decoded logs, form audits, composition failure
> and explicitly cited CU regression IR. Completed trials are separately
> compressed inside it, with verified content hashes. Unused owned build
> directories and duplicate archives were removed before builds; one directory
> per active variant was reused. Final compression is integrity/hash checked
> before expanded evidence and owned intermediates are removed. The final
> shared-disk reading is 77% used; no other lane's files were removed.

Recorded command/input/tool observations:

- `results/v-btf-global-imports-20261005/candidate/12411-9.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/v-btf-global-imports/compiler/machine.so -passes=function(instcombine,dce),u-prune-unused-externs,verify /workspaces/repository/.build/v-btf-global-imports/cohort/functions/12411/8.bc -o /workspaces/repository/.build/v-btf-global-imports/cohort/functions/12411/9.bc
- `results/v-btf-global-imports-20261005/candidate/13013-codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/v-btf-global-imports/cohort/functions/13013/10.bc -o /workspaces/repository/.build/v-btf-global-imports/cohort/objects/13013.o
- `results/v-btf-global-imports-20261005/candidate/13438-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/v-btf-global-imports/compiler/route_publish.so -passes=ebpfos-route-publish-entry,verify /workspaces/repository/.build/v-btf-global-imports/cohort/functions/13438/entry.bc -o /workspaces/repository/.build/v-btf-global-imports/cohort/functions/13438/entry-0.bc

Observed results (source statements, including failed attempts):

- `results/v-btf-global-imports-20261005/candidate/12411-9.log`: LLVM ERROR: Instruction Combining did not reach a fixpoint after 1 iterations
- `results/v-btf-global-imports-20261005/candidate/13013-codegen.log`: error: couldn't allocate output register for constraint '{cx}' at line 5089020
- `results/v-btf-global-imports-20261005/artifact-sha256.json`: type-pass-libraries.txt=8d8d5b6dd9e53cdd674b637a9e897914b3cfd1f2d06720da41f8e2715376ad57
- `results/v-btf-global-imports-20261005/artifact-sha256.json`: counts-final.json=c2644a3a009ad3c018bee18f675cd93277e803da7be15e59a02afd367669db94
- `results/v-btf-global-imports-20261005/artifact-sha256.json`: counts-current.json=43bd13a487ddeae5728e9150d4b5d417a5d474a2e0f06ac813fde1cd9b885768
- `v-btf-global-imports-20261005.tar.gz:artifact-counts`: member_bytes=1500366851
- `v-btf-global-imports-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=1132
- `v-btf-global-imports-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=30

The extract contains 199,061 observation/field/table rows from 2722 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 44,578 regular files and read 23,023 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- results/v-btf-global-imports-20261005/candidate-form-audit-initial-malformed.json: JSON parsing failed; preserved diagnostic lines only
- results/v-btf-global-imports-20261005/control-form-audit-initial-malformed.json: JSON parsing failed; preserved diagnostic lines only
- results/v-btf-global-imports-20261005/current-comparison.tsv: no unambiguous named header; cells retained by position, column meanings need review
- results/v-btf-global-imports-20261005/full-comparison.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [v-btf-global-imports-20261005.tar.gz.001.csv](v-btf-global-imports-20261005.tar.gz.001.csv), [v-btf-global-imports-20261005.tar.gz.002.csv](v-btf-global-imports-20261005.tar.gz.002.csv), [v-btf-global-imports-20261005.tar.gz.003.csv](v-btf-global-imports-20261005.tar.gz.003.csv), [v-btf-global-imports-20261005.tar.gz.004.csv](v-btf-global-imports-20261005.tar.gz.004.csv), [v-btf-global-imports-20261005.tar.gz.005.csv](v-btf-global-imports-20261005.tar.gz.005.csv), [v-btf-global-imports-20261005.tar.gz.006.csv](v-btf-global-imports-20261005.tar.gz.006.csv), [v-btf-global-imports-20261005.tar.gz.007.csv](v-btf-global-imports-20261005.tar.gz.007.csv), [v-btf-global-imports-20261005.tar.gz.008.csv](v-btf-global-imports-20261005.tar.gz.008.csv), [v-btf-global-imports-20261005.tar.gz.009.csv](v-btf-global-imports-20261005.tar.gz.009.csv), [v-btf-global-imports-20261005.tar.gz.010.csv](v-btf-global-imports-20261005.tar.gz.010.csv), [v-btf-global-imports-20261005.tar.gz.011.csv](v-btf-global-imports-20261005.tar.gz.011.csv), [v-btf-global-imports-20261005.tar.gz.012.csv](v-btf-global-imports-20261005.tar.gz.012.csv), [v-btf-global-imports-20261005.tar.gz.013.csv](v-btf-global-imports-20261005.tar.gz.013.csv), [v-btf-global-imports-20261005.tar.gz.014.csv](v-btf-global-imports-20261005.tar.gz.014.csv), [v-btf-global-imports-20261005.tar.gz.015.csv](v-btf-global-imports-20261005.tar.gz.015.csv), [v-btf-global-imports-20261005.tar.gz.016.csv](v-btf-global-imports-20261005.tar.gz.016.csv), [v-btf-global-imports-20261005.tar.gz.017.csv](v-btf-global-imports-20261005.tar.gz.017.csv), [v-btf-global-imports-20261005.tar.gz.018.csv](v-btf-global-imports-20261005.tar.gz.018.csv), [v-btf-global-imports-20261005.tar.gz.019.csv](v-btf-global-imports-20261005.tar.gz.019.csv), [v-btf-global-imports-20261005.tar.gz.020.csv](v-btf-global-imports-20261005.tar.gz.020.csv), [v-btf-global-imports-20261005.tar.gz.021.csv](v-btf-global-imports-20261005.tar.gz.021.csv), [v-btf-global-imports-20261005.tar.gz.022.csv](v-btf-global-imports-20261005.tar.gz.022.csv), [v-btf-global-imports-20261005.tar.gz.023.csv](v-btf-global-imports-20261005.tar.gz.023.csv), [v-btf-global-imports-20261005.tar.gz.024.csv](v-btf-global-imports-20261005.tar.gz.024.csv), [v-btf-global-imports-20261005.tar.gz.025.csv](v-btf-global-imports-20261005.tar.gz.025.csv), [v-btf-global-imports-20261005.tar.gz.026.csv](v-btf-global-imports-20261005.tar.gz.026.csv), [v-btf-global-imports-20261005.tar.gz.027.csv](v-btf-global-imports-20261005.tar.gz.027.csv), [v-btf-global-imports-20261005.tar.gz.028.csv](v-btf-global-imports-20261005.tar.gz.028.csv), [v-btf-global-imports-20261005.tar.gz.029.csv](v-btf-global-imports-20261005.tar.gz.029.csv), [v-btf-global-imports-20261005.tar.gz.030.csv](v-btf-global-imports-20261005.tar.gz.030.csv), [v-btf-global-imports-20261005.tar.gz.031.csv](v-btf-global-imports-20261005.tar.gz.031.csv).
