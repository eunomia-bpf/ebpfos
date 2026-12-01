# sc-addressable-effects-20261010.tar.gz

Recorded 2026-10-10 from `results/sc-addressable-effects-20261010.tar.gz`. Run date 2026-10-10 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/addressable-effects.md](../../archive/experiments/sc-static-calls/addressable-effects.md):

> Raw: `results/sc-addressable-effects-20261010.tar.gz` (`before.jsonl`,
> `after.jsonl`, `delta.json`, `checks.json`, `probe.cpp`, paired headers,
> `product.patch`, build/control/run logs, `plugin-discovery.json`, `check.py`,
> `commands.json`, `base-commit.txt`, `compiler.txt`).
> LLVM 18.1.3; canonical inputs read in place. No whole-image batch or new fixture.

Recorded command/input/tool observations:

- `sc-addressable-effects-20261010/compiler.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `sc-addressable-effects-20261010/build-plugin.log`: In file included from /workspaces/repository/tools/componentizer/static_calls/pass.cpp:6:
- `sc-addressable-effects-20261010/controls.log`: Native fixed-array elements and first flexible-tail element identify containers; bounds and nominal identity remain separate: pass
- `sc-addressable-effects-20261010/controls.log`: record_instance_wrap_controls unbounded=0 unbounded_scope=0 inbounds_unbounded=0 narrow_data=1 power_data=1 power_callback_data=0 power_callback_scope=1 wrapped_callback_data=0 wrapped_callback_scope=1
- `sc-addressable-effects-20261010/controls.log`: Indexed aggregate fields retain native BTF identity; layout-only producer guesses and changed physical storage refused: pass
- `sc-addressable-effects-20261010/controls.log`: Exact current CPU rebasing retains native fields and spans; unknown selectors, changed GS loads, non-CPU templates and code/crossing spans refused: pass
- `sc-addressable-effects-20261010/controls.log`: Closed private scalar inputs and guarded unit induction retain bounded native effects; public, address-taken, unknown inputs, endpoint seeds, skipped endpoints and callback crossings refused: pass

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

The completed source comparison builds the before and after C++ call-effect analyses against canonical inputs read in place. The [CSV](sc-addressable-effects-20261010.tar.gz.001.csv) and following pages preserve both per-call measurements, deltas and control results. Prefetch and assume calls stop appearing as writes to addressable source storage; other call effects remain unchanged in the recorded comparison. The controls check unchanged source bodies and call attributes, writable aliases, global writes and operand bundles. The [SC analysis](../../archive/experiments/sc-static-calls/addressable-effects.md) explains the effect classification. This precision improvement is a host source-analysis result, without KVM execution or a closed set of field producers. Whole-kernel admission remains pending.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 22 regular files and read 18 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [sc-addressable-effects-20261010.tar.gz.001.csv](sc-addressable-effects-20261010.tar.gz.001.csv), [sc-addressable-effects-20261010.tar.gz.002.csv](sc-addressable-effects-20261010.tar.gz.002.csv), [sc-addressable-effects-20261010.tar.gz.003.csv](sc-addressable-effects-20261010.tar.gz.003.csv), [sc-addressable-effects-20261010.tar.gz.004.csv](sc-addressable-effects-20261010.tar.gz.004.csv), [sc-addressable-effects-20261010.tar.gz.005.csv](sc-addressable-effects-20261010.tar.gz.005.csv), [sc-addressable-effects-20261010.tar.gz.006.csv](sc-addressable-effects-20261010.tar.gz.006.csv), [sc-addressable-effects-20261010.tar.gz.007.csv](sc-addressable-effects-20261010.tar.gz.007.csv).
