# sc-caller-guards-20261011.tar.gz

Recorded 2026-10-10 from `results/sc-caller-guards-20261011.tar.gz`. Run date 2026-10-11 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/CALLER-PATH-SPANS-20261011.md](../../archive/experiments/sc-static-calls/CALLER-PATH-SPANS-20261011.md):

> Key CSV. Raw:
> `results/sc-caller-guards-20261011/`, compressed as
> `results/sc-caller-guards-20261011.tar.gz`; queries, compiler snapshots,
> boundary checks and failed-control repairs retained. No guest or image batch.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `sc-caller-guards-20261011/controls-before.log`: Private caller path control failed: bounded small input direct=0 joined=0
- `sc-caller-guards-20261011/controls-build-failed.log`: tools/componentizer/static_calls/test_object_types.cpp:4203:52: error: no member named 'eraseFromParent' in 'llvm::Value'
- `sc-caller-guards-20261011/build-context.json`: product_dependencies.tools/componentizer/static_calls/pass.cpp=d97db74bb452c2d93d7ae58d5b48e141956be21e703402346eea915b645a3fae
- `sc-caller-guards-20261011/controls-before.log`: Native fixed-array elements and first flexible-tail element identify containers; bounds and nominal identity remain separate: pass
- `sc-caller-guards-20261011/controls-before.log`: record_instance_wrap_controls unbounded=0 unbounded_scope=0 inbounds_unbounded=0 narrow_data=1 power_data=1 power_callback_data=0 power_callback_scope=1 wrapped_callback_data=0 wrapped_callback_scope=1
- `sc-caller-guards-20261011/static-tests.log`: Registration descriptor/object reads retain paired probes and residual writes; all mutable sets stay open: pass
- `sc-caller-guards-20261011/static-tests.log`: Static update uses copied source field effects; unknown writers remain open: pass
- `sc-caller-guards-20261011/static-tests.log`: Nested record/union initializer leaves and nested source stores retained: pass

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 475 regular files and read 182 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [sc-caller-guards-20261011.tar.gz.001.csv](sc-caller-guards-20261011.tar.gz.001.csv), [sc-caller-guards-20261011.tar.gz.002.csv](sc-caller-guards-20261011.tar.gz.002.csv), [sc-caller-guards-20261011.tar.gz.003.csv](sc-caller-guards-20261011.tar.gz.003.csv), [sc-caller-guards-20261011.tar.gz.004.csv](sc-caller-guards-20261011.tar.gz.004.csv), [sc-caller-guards-20261011.tar.gz.005.csv](sc-caller-guards-20261011.tar.gz.005.csv), [sc-caller-guards-20261011.tar.gz.006.csv](sc-caller-guards-20261011.tar.gz.006.csv), [sc-caller-guards-20261011.tar.gz.007.csv](sc-caller-guards-20261011.tar.gz.007.csv), [sc-caller-guards-20261011.tar.gz.008.csv](sc-caller-guards-20261011.tar.gz.008.csv), [sc-caller-guards-20261011.tar.gz.009.csv](sc-caller-guards-20261011.tar.gz.009.csv).
