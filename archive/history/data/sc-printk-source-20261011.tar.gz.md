# sc-printk-source-20261011.tar.gz

Recorded 2026-10-10 from `results/sc-printk-source-20261011.tar.gz`. Run date 2026-10-11 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/RETURNED-BUFFER-SPANS-20261011.md](../../archive/experiments/sc-static-calls/RETURNED-BUFFER-SPANS-20261011.md):

> The adjacent key CSV retains every paired
> query row and 21 return-flow boundary verdicts. Both compiler suites pass;
> the old header fails the required positive return-flow control.
> Raw: `results/sc-printk-source-20261011/`,
> compressed as `results/sc-printk-source-20261011.tar.gz`: source/caller queries,
> old/final headers, compiler dependencies and controls, including failed builds
> and the corrected byte-offset/member-ordinal control. No guest was launched.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `sc-printk-source-20261011/indirect-publish-tests/argument_taken_fixture-bindings.json`: callback_refusals[0].reason=callback_prototype_mismatch
- `sc-printk-source-20261011/controls-build-failed.log`: tools/componentizer/static_calls/test_object_types.cpp:4199:31: error: no matching member function for call to 'push_back'
- `sc-printk-source-20261011/indirect-publish-tests/indirect_effect_fixture.json`: unattributed_writes[0].reason=opaque_indirect_memory_effect
- `sc-printk-source-20261011/indirect-publish-tests/clear-partial-callback-discovery.json`: scoped_unknown_writes[0].reason=memory_intrinsic
- `sc-printk-source-20261011/indirect-publish-tests/clear-partial-callback-discovery.json`: unattributed_writes[0].reason=opaque_indirect_memory_effect
- `sc-printk-source-20261011/controls-labels-repeat.log`: Unused mixed operands retain complete output spills: data/decoded NOP accepted; callbacks, overruns, missing widths, operand references and implicit memory remain protected; IR unchanged: pass
- `sc-printk-source-20261011/controls-labels-repeat.log`: Wrapped erased stores and assembly outputs retain native callback formals, literal code values and instruction displacements: pass
- `sc-printk-source-20261011/controls-labels-repeat.log`: Finite native pointer fields retain only common pointees; possibly poison frozen selectors, mixed/unaligned/scalar/unknown/overrun fields and seedless cycles refuse: pass

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 490 regular files and read 195 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [sc-printk-source-20261011.tar.gz.001.csv](sc-printk-source-20261011.tar.gz.001.csv), [sc-printk-source-20261011.tar.gz.002.csv](sc-printk-source-20261011.tar.gz.002.csv), [sc-printk-source-20261011.tar.gz.003.csv](sc-printk-source-20261011.tar.gz.003.csv), [sc-printk-source-20261011.tar.gz.004.csv](sc-printk-source-20261011.tar.gz.004.csv), [sc-printk-source-20261011.tar.gz.005.csv](sc-printk-source-20261011.tar.gz.005.csv), [sc-printk-source-20261011.tar.gz.006.csv](sc-printk-source-20261011.tar.gz.006.csv), [sc-printk-source-20261011.tar.gz.007.csv](sc-printk-source-20261011.tar.gz.007.csv), [sc-printk-source-20261011.tar.gz.008.csv](sc-printk-source-20261011.tar.gz.008.csv), [sc-printk-source-20261011.tar.gz.009.csv](sc-printk-source-20261011.tar.gz.009.csv).
