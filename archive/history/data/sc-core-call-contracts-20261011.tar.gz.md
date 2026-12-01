# sc-core-call-contracts-20261011.tar.gz

Recorded 2026-10-10 from `results/sc-core-call-contracts-20261011.tar.gz`. Run date 2026-10-11 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/SOURCE-EFFECT-COMPLETENESS-20261011.md](../../archive/experiments/sc-static-calls/SOURCE-EFFECT-COMPLETENESS-20261011.md):

> Raw `results/sc-core-call-contracts-20261011/`, compressed after publication
> as `results/sc-core-call-contracts-20261011.tar.gz`, retains commands, canonical
> input references, inherited compiler identities, frozen repaired source,
> paired queries and compiler controls. This fixes a partial-reader correctness
> bug; it predicts no gain for fully materialized WK input. No image round,
> closure fixture, verifier load or source execution was run.

Recorded command/input/tool observations:

- `sc-core-call-contracts-20261011/commands.txt`: baseline-lowering-query linked-ir.bc vmlinux.btf functions.txt lower
- `sc-core-call-contracts-20261011/commands.txt`: candidate-lowering-query linked-ir.bc vmlinux.btf functions.txt lower
- `sc-core-call-contracts-20261011/commands.txt`: Canonical inputs are referenced at /workspaces/canonical/20261006-2d3e88d9f/.

Observed results (source statements, including failed attempts):

- `sc-core-call-contracts-20261011/indirect-controls/argument_taken_fixture-bindings.json`: callback_refusals[0].reason=callback_prototype_mismatch
- `sc-core-call-contracts-20261011/indirect-controls.log`: {"bounded_private_writer_variants":15,"dispatch_lowered":false,"fields":2,"indexed_private_storage_variants":13,"mode":"mismatch","nominal_authority_unchanged":true,"overrun_refused":true,"prototype_refused":true,"raw_observer_refused":false,"targets":1,"unknown_input_refused":true}
- `sc-core-call-contracts-20261011/checks.json`: known_targets_and_prototype_verdicts_preserved=true
- `sc-core-call-contracts-20261011/indirect-controls/argument_escape_fixture-bindings.json`: write_effects.unattributed_by_reason.opaque_indirect_memory_effect=5
- `sc-core-call-contracts-20261011/indirect-controls/argument_escape_fixture-bindings.json`: write_effects.unattributed_write_sites[0].reason=opaque_indirect_memory_effect
- `sc-core-call-contracts-20261011/static-controls.log`: Registration descriptor/object reads retain paired probes and residual writes; all mutable sets stay open: pass
- `sc-core-call-contracts-20261011/static-controls.log`: Static update uses copied source field effects; unknown writers remain open: pass
- `sc-core-call-contracts-20261011/static-controls.log`: Nested record/union initializer leaves and nested source stores retained: pass

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1,210 regular files and read 185 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- sc-core-call-contracts-20261011/publication/archive/experiments/sc-static-calls/source-effect-completeness-20261011.csv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [sc-core-call-contracts-20261011.tar.gz.001.csv](sc-core-call-contracts-20261011.tar.gz.001.csv), [sc-core-call-contracts-20261011.tar.gz.002.csv](sc-core-call-contracts-20261011.tar.gz.002.csv), [sc-core-call-contracts-20261011.tar.gz.003.csv](sc-core-call-contracts-20261011.tar.gz.003.csv), [sc-core-call-contracts-20261011.tar.gz.004.csv](sc-core-call-contracts-20261011.tar.gz.004.csv), [sc-core-call-contracts-20261011.tar.gz.005.csv](sc-core-call-contracts-20261011.tar.gz.005.csv), [sc-core-call-contracts-20261011.tar.gz.006.csv](sc-core-call-contracts-20261011.tar.gz.006.csv), [sc-core-call-contracts-20261011.tar.gz.007.csv](sc-core-call-contracts-20261011.tar.gz.007.csv), [sc-core-call-contracts-20261011.tar.gz.008.csv](sc-core-call-contracts-20261011.tar.gz.008.csv), [sc-core-call-contracts-20261011.tar.gz.009.csv](sc-core-call-contracts-20261011.tar.gz.009.csv).
