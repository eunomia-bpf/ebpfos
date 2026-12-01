# p-narrow-xchg-20261011.tar.gz

Recorded 2026-10-10 from `results/p-narrow-xchg-20261011.tar.gz`. Run date 2026-10-11 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/BATCH.md](../../../experiments/p-asm-files/BATCH.md):

> Narrow-XCHG binding CSV cites
> `results/p-narrow-xchg-20261011/` (compressed as
> `results/p-narrow-xchg-20261011.tar.gz`). LLVM 18.1.3 host controls only;
> two original WK `052645` inputs queried without changing their IR.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-narrow-xchg-20261011/baseline-controls.log`: test_bound_exact_width_old_value_and_footprint (__main__.NarrowExchange.test_bound_exact_width_old_value_and_footprint) (bits=8, alignment=1, prefix='') ... FAIL
- `p-narrow-xchg-20261011/baseline-controls.log`: test_bound_exact_width_old_value_and_footprint (__main__.NarrowExchange.test_bound_exact_width_old_value_and_footprint) (bits=8, alignment=1, prefix='lock ') ... FAIL
- `p-narrow-xchg-20261011/baseline-controls.log`: test_bound_exact_width_old_value_and_footprint (__main__.NarrowExchange.test_bound_exact_width_old_value_and_footprint) (bits=16, alignment=1, prefix='') ... FAIL
- `p-narrow-xchg-20261011/test_asm_mc_refusal.py.log`: test_encoded_instructions_keep_the_decoded_failure (__main__.McRefusal.test_encoded_instructions_keep_the_decoded_failure) ... ok
- `p-narrow-xchg-20261011/test_asm_narrow_atomic_words.py.log`: test_following_write_or_bypass_cannot_initialize_neighbors (__main__.AtomicWords.test_following_write_or_bypass_cannot_initialize_neighbors) ... ok
- `p-narrow-xchg-20261011/wide-regression-initial-failure.json`: error=AssertionError

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 60 regular files and read 44 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- p-narrow-xchg-20261011/key-data.csv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [p-narrow-xchg-20261011.tar.gz.001.csv](p-narrow-xchg-20261011.tar.gz.001.csv).
