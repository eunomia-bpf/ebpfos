# sc-cpu-area-source-20261011.tar.gz

Recorded 2026-10-10 from `results/sc-cpu-area-source-20261011.tar.gz`. Run date 2026-10-11 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/CPU-AREA-SOURCE-20261011.md](../../archive/experiments/sc-static-calls/CPU-AREA-SOURCE-20261011.md):

> Key CSV. Raw
> `results/sc-cpu-area-source-20261011/`, compressed after publication to
> `results/sc-cpu-area-source-20261011.tar.gz`, retains the frozen compiler pair,
> derived five-body IR, paired JSON, identities, commands and all failed/passing
> controls. Final checks reference WK's frozen `743b4ca42` image in place
> (SHA256 `3a8ebcedd0cf`), with unchanged before/after hashes. An earlier shared
> image changed during testing; that pair receives no causal credit. Initial
> extraction omitted three actual variable definitions, correctly yielding no
> data-write gain. Failed control setup/expectations and bitcode metadata-kind
> differences are retained. Whole-image admission and separate-native differential
> remain pending; no SC full run or closure fixture was built.

Recorded command/input/tool observations:

- `sc-cpu-area-source-20261011/commands.txt`: Frozen compiler pair: git archive 732aec936 tools/componentizer; matching libbpf headers in both trees. Candidate differs in the three SC source paths recorded in comparison.json. No canonical IR, BTF or images copied.
- `sc-cpu-area-source-20261011/commands.txt`: Initial extraction: llvm-extract --func=__mutex_lock --func=__schedule --func=trace_buffer_unlock_commit_regs --func=ktime_get_with_offset --func=handle_mm_fault /workspaces/canonical/20261006-2d3e88d9f/linked-ir.bc -o definitions-stripped.bc
- `sc-cpu-area-source-20261011/commands.txt`: Final extraction: same five functions plus --glob=__preempt_count --glob=trace_buffered_event_cnt --glob=user_stack_count, output core.bc. Actual source definitions, not synthesized initializers.

Observed results (source statements, including failed attempts):

- `sc-cpu-area-source-20261011/baseline/tools/componentizer/BTF-TYPES.md`: and tags, a skipped ABI mismatch, and repeated-pass idempotence:
- `sc-cpu-area-source-20261011/baseline/tools/componentizer/idioms/README.md`: now passes with 32 bytes of backing rather than 64; 16 bytes remain rejected.
- `sc-cpu-area-source-20261011/baseline/tools/componentizer/BTF-TYPES.md`: Build and run the C++ LLVM pass with the matching native BTF:
- `sc-cpu-area-source-20261011/baseline/tools/componentizer/BTF-TYPES.md`: -load-pass-plugin=.build/v-btf-types/btf-types.so \
- `sc-cpu-area-source-20261011/baseline/tools/componentizer/BTF-TYPES.md`: When its prototype changes, the C++ pass updates both
- `sc-cpu-area-source-20261011/static-final-controls.log`: Registration descriptor/object reads retain paired probes and residual writes; all mutable sets stay open: pass
- `sc-cpu-area-source-20261011/static-final-controls.log`: Static update uses copied source field effects; unknown writers remain open: pass
- `sc-cpu-area-source-20261011/static-final-controls.log`: Nested record/union initializer leaves and nested source stores retained: pass

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 2,498 regular files and read 333 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- sc-cpu-area-source-20261011/baseline/tools/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review
- sc-cpu-area-source-20261011/baseline/tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- sc-cpu-area-source-20261011/candidate/tools/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review
- sc-cpu-area-source-20261011/candidate/tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [sc-cpu-area-source-20261011.tar.gz.001.csv](sc-cpu-area-source-20261011.tar.gz.001.csv), [sc-cpu-area-source-20261011.tar.gz.002.csv](sc-cpu-area-source-20261011.tar.gz.002.csv), [sc-cpu-area-source-20261011.tar.gz.003.csv](sc-cpu-area-source-20261011.tar.gz.003.csv), [sc-cpu-area-source-20261011.tar.gz.004.csv](sc-cpu-area-source-20261011.tar.gz.004.csv), [sc-cpu-area-source-20261011.tar.gz.005.csv](sc-cpu-area-source-20261011.tar.gz.005.csv), [sc-cpu-area-source-20261011.tar.gz.006.csv](sc-cpu-area-source-20261011.tar.gz.006.csv), [sc-cpu-area-source-20261011.tar.gz.007.csv](sc-cpu-area-source-20261011.tar.gz.007.csv), [sc-cpu-area-source-20261011.tar.gz.008.csv](sc-cpu-area-source-20261011.tar.gz.008.csv), [sc-cpu-area-source-20261011.tar.gz.009.csv](sc-cpu-area-source-20261011.tar.gz.009.csv), [sc-cpu-area-source-20261011.tar.gz.010.csv](sc-cpu-area-source-20261011.tar.gz.010.csv), [sc-cpu-area-source-20261011.tar.gz.011.csv](sc-cpu-area-source-20261011.tar.gz.011.csv), [sc-cpu-area-source-20261011.tar.gz.012.csv](sc-cpu-area-source-20261011.tar.gz.012.csv), [sc-cpu-area-source-20261011.tar.gz.013.csv](sc-cpu-area-source-20261011.tar.gz.013.csv), [sc-cpu-area-source-20261011.tar.gz.014.csv](sc-cpu-area-source-20261011.tar.gz.014.csv), [sc-cpu-area-source-20261011.tar.gz.015.csv](sc-cpu-area-source-20261011.tar.gz.015.csv), [sc-cpu-area-source-20261011.tar.gz.016.csv](sc-cpu-area-source-20261011.tar.gz.016.csv), [sc-cpu-area-source-20261011.tar.gz.017.csv](sc-cpu-area-source-20261011.tar.gz.017.csv), [sc-cpu-area-source-20261011.tar.gz.018.csv](sc-cpu-area-source-20261011.tar.gz.018.csv).
