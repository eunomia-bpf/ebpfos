# v-dynptr-unused-20261011.tar.gz

Recorded 2026-10-10 from `results/v-dynptr-unused-20261011.tar.gz`. Run date 2026-10-11 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/DYNPTR-UNUSED-REGRESSION-20261011.md](../../../experiments/v-verifier/DYNPTR-UNUSED-REGRESSION-20261011.md):

> The existing generic unused-input control retains argument-producer side
> effects and matches all six output words; four ordinary exports independently
> verify in stock Linux #108. Canonical IR/BTF/images remain references.
> Key data and
> paired observations cite
> `results/v-dynptr-unused-20261011/`, compressed as the adjacent `.tar.gz`:
> compiler snapshot, build attempts, derived unit/objects, named verdicts and
> both differential guest logs. Only this affected Linux function was loaded.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-dynptr-unused-20261011/compiler/tools/componentizer/BTF-TYPES.md`: and tags, a skipped ABI mismatch, and repeated-pass idempotence:
- `v-dynptr-unused-20261011/compiler/tools/componentizer/idioms/README.md`: now passes with 32 bytes of backing rather than 64; 16 bytes remain rejected.
- `v-dynptr-unused-20261011/compiler/tools/componentizer/BTF-TYPES.md`: Build and run the C++ LLVM pass with the matching native BTF:
- `v-dynptr-unused-20261011/compiler/tools/componentizer/BTF-TYPES.md`: -load-pass-plugin=.build/v-btf-types/btf-types.so \
- `v-dynptr-unused-20261011/compiler/tools/componentizer/BTF-TYPES.md`: When its prototype changes, the C++ pass updates both
- `v-dynptr-unused-20261011/wk-identity.json`: compiler.loop-counts.so=fcdfd7aa2c4b9b276eff11a330984bfa65d2b701e06ada0ade92c848f1b9fc7a
- `v-dynptr-unused-20261011/wk-row.json`: admitted=False
- `v-dynptr-unused-20261011/wk-row.json`: own_body_verdict=not_checked

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 794 regular files and read 49 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- v-dynptr-unused-20261011/compiler/tools/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-dynptr-unused-20261011/compiler/tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [v-dynptr-unused-20261011.tar.gz.001.csv](v-dynptr-unused-20261011.tar.gz.001.csv), [v-dynptr-unused-20261011.tar.gz.002.csv](v-dynptr-unused-20261011.tar.gz.002.csv).
