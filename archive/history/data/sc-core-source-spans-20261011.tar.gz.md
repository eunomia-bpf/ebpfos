# sc-core-source-spans-20261011.tar.gz

Recorded 2026-10-10 from `results/sc-core-source-spans-20261011.tar.gz`. Run date 2026-10-11 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/CORE-SOURCE-SPANS-20261011.md](../../archive/experiments/sc-static-calls/CORE-SOURCE-SPANS-20261011.md):

> Key CSV. Raw
> `results/sc-core-source-spans-20261011/`, compressed after publication to
> `results/sc-core-source-spans-20261011.tar.gz`, retains frozen source, both
> withheld candidates, query, all three outputs, build logs, commands and hashes.
> The five-body extract retains declarations outside its scope; its store
> counts are not WK's linked-image counts. Canonical assets stayed in place.

Recorded command/input/tool observations:

- `sc-core-source-spans-20261011/commands.txt`: git archive <source-parent.txt> tools/componentizer; preserve the pinned kernel/tools/lib/bpf headers alongside the snapshot.
- `sc-core-source-spans-20261011/commands.txt`: llvm-extract --func=dequeue_entities --func=__dequeue_entity --func=__schedule --func=setup_arch --func=register_refined_jiffies .build/wk-whole-kernel/20261011T081925Z/prepared/linked.bc -o core.bc
- `sc-core-source-spans-20261011/commands.txt`: llvm-dis core.bc -o core.ll

Observed results (source statements, including failed attempts):

- `sc-core-source-spans-20261011/tools/componentizer/BTF-TYPES.md`: and tags, a skipped ABI mismatch, and repeated-pass idempotence:
- `sc-core-source-spans-20261011/tools/componentizer/idioms/README.md`: now passes with 32 bytes of backing rather than 64; 16 bytes remain rejected.
- `sc-core-source-spans-20261011/tools/componentizer/compose/README.md`: ordinary relocation; the whole composed root and its subprograms must pass
- `sc-core-source-spans-20261011/tools/componentizer/compose/README.md`: admission of their composition: stack depth, context and pointer constraints
- `sc-core-source-spans-20261011/tools/componentizer/component_link/README.md`: write declarations stay on cloned operations. No result buffer or permission is
- `sc-core-source-spans-20261011/comparison.json`: store_counts[0]=47
- `sc-core-source-spans-20261011/comparison.json`: store_counts[1]=47
- `sc-core-source-spans-20261011/comparison.json`: store_counts[2]=47

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 767 regular files and read 30 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- sc-core-source-spans-20261011/tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- sc-core-source-spans-20261011/tools/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [sc-core-source-spans-20261011.tar.gz.001.csv](sc-core-source-spans-20261011.tar.gz.001.csv), [sc-core-source-spans-20261011.tar.gz.002.csv](sc-core-source-spans-20261011.tar.gz.002.csv), [sc-core-source-spans-20261011.tar.gz.003.csv](sc-core-source-spans-20261011.tar.gz.003.csv).
