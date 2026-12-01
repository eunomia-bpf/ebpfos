# sc-update-key-fields-20261012T065532Z.tar.gz

Recorded 2026-10-10 from `results/sc-update-key-fields-20261012T065532Z.tar.gz`. Run date 2026-10-12T06:55:32Z (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/UPDATE-KEY-FIELDS-20261012.md](../../archive/experiments/sc-static-calls/UPDATE-KEY-FIELDS-20261012.md):

> Key CSV. Raw commands, frozen compiler
> `1be01a247`, paired reports and two signal-9 reader failures:
> `results/sc-update-key-fields-20261012T065532Z/`, retained as
> `results/sc-update-key-fields-20261012T065532Z.tar.gz`. The compact sequential
> retry passes with a shared LLVM slot tracker. The post-failure OOM counter
> is cumulative and does not identify either process's cause. Canonical inputs
> were read in place; no new fixture, full compiler run or KVM run.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `sc-update-key-fields-20261012T065532Z/base/tools/componentizer/BTF-TYPES.md`: and tags, a skipped ABI mismatch, and repeated-pass idempotence:
- `sc-update-key-fields-20261012T065532Z/base/tools/componentizer/idioms/README.md`: now passes with 32 bytes of backing rather than 64; 16 bytes remain rejected.
- `sc-update-key-fields-20261012T065532Z/after.json`: update_site_count=4
- `sc-update-key-fields-20261012T065532Z/base/tools/componentizer/BTF-TYPES.md`: Build and run the C++ LLVM pass with the matching native BTF:
- `sc-update-key-fields-20261012T065532Z/base/tools/componentizer/BTF-TYPES.md`: -load-pass-plugin=.build/v-btf-types/btf-types.so \
- `sc-update-key-fields-20261012T065532Z/before.json`: update_site_count=4
- `sc-update-key-fields-20261012T065532Z/canonical-receipt.json`: count=1012
- `sc-update-key-fields-20261012T065532Z/publication-source-hashes.json`: tools/componentizer/static_calls/pass.cpp=ec4e978deb1ec1cde957e2d4009466ad6fdac451968e9d57b7e07bc9294cdf1a

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 894 regular files and read 62 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- sc-update-key-fields-20261012T065532Z/after-v1.json: JSON parsing failed; preserved diagnostic lines only
- sc-update-key-fields-20261012T065532Z/base/tools/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review
- sc-update-key-fields-20261012T065532Z/base/tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- sc-update-key-fields-20261012T065532Z/before-v1.json: JSON parsing failed; preserved diagnostic lines only

CSV extracts: [sc-update-key-fields-20261012T065532Z.tar.gz.001.csv](sc-update-key-fields-20261012T065532Z.tar.gz.001.csv), [sc-update-key-fields-20261012T065532Z.tar.gz.002.csv](sc-update-key-fields-20261012T065532Z.tar.gz.002.csv).
