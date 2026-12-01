# v-pointer-predicates-20261011.tar.gz

Recorded 2026-10-10 from `results/v-pointer-predicates-20261011.tar.gz`. Run date 2026-10-11 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/POINTER-PREDICATES-20261011.md](../../../experiments/v-verifier/POINTER-PREDICATES-20261011.md):

> Key data,
> WK selected rows and
> all paired observations cite
> `results/v-pointer-predicates-20261011/`, compressed as the adjacent `.tar.gz`:
> selected source unit, compiler snapshot/build commands, before/after objects,
> named verifier records, generic control artifacts and both guest logs.
> Canonical IR/BTF/images are referenced in place. Whole-image credit belongs
> to WK's next containing full run.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-pointer-predicates-20261011/attempt1-differential/bpf-kvm.log`: libbpf: prog '__v_scalar_driver': BPF program load failed: -EACCES
- `v-pointer-predicates-20261011/attempt1-differential/bpf-kvm.log`: libbpf: prog '__v_scalar_driver': failed to load: -EACCES
- `v-pointer-predicates-20261011/attempt1-differential/bpf-kvm.log`: libbpf: failed to load object '/program.o'
- `v-pointer-predicates-20261011/wk-selected-rows.json`: [198].own_body_admitted=false
- `v-pointer-predicates-20261011/wk-selected-rows.json`: [198].own_body_verdict=not_checked
- `v-pointer-predicates-20261011/wk-selected-rows.json`: [198].verdict_cache_key=1b631aa25fa84653452cd594b08b23d8fdd42fe2e2d4ec9e5e4793b3e933c8ab

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 880 regular files and read 107 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- v-pointer-predicates-20261011/compiler/tools/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-pointer-predicates-20261011/compiler/tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [v-pointer-predicates-20261011.tar.gz.001.csv](v-pointer-predicates-20261011.tar.gz.001.csv), [v-pointer-predicates-20261011.tar.gz.002.csv](v-pointer-predicates-20261011.tar.gz.002.csv), [v-pointer-predicates-20261011.tar.gz.003.csv](v-pointer-predicates-20261011.tar.gz.003.csv).
