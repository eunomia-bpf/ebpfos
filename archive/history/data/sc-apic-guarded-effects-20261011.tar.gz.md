# sc-apic-guarded-effects-20261011.tar.gz

Recorded 2026-10-10 from `results/sc-apic-guarded-effects-20261011.tar.gz`. Run date 2026-10-11 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/APIC-GUARDED-COPIES-20261011.md](../../archive/experiments/sc-static-calls/APIC-GUARDED-COPIES-20261011.md):

> The old compiler fails the new guarded-copy control. The candidate passes
> both compiler suites. A focused paired check preserves targets, unknowns
> and IR for eight generic fields; unrelated guards, volatile reloads and
> mixed guarded/unguarded copies retain NULL. Unknown callable inputs remain
> unknown. No whole-image batch or guest is launched.
>
> Key CSV. Frozen inputs, commands, paired
> queries and controls: `results/sc-apic-guarded-effects-20261011.tar.gz`.

Recorded command/input/tool observations:

- `sc-apic-guarded-effects-20261011/compiler.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `sc-apic-guarded-effects-20261011/static-tests/__SCK__open-rejection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-apic-guarded-effects-20261011/plugin-after.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-apic-guarded-effects-20261011/static-tests/lowered.bc -disable-output
- `sc-apic-guarded-effects-20261011/static-tests/__SCK__sample-rejection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-apic-guarded-effects-20261011/plugin-after.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-apic-guarded-effects-20261011/static-tests/lowered.bc -disable-output

Observed results (source statements, including failed attempts):

- `sc-apic-guarded-effects-20261011/after-tests/argument_taken_fixture-bindings.json`: callback_refusals[0].reason=callback_prototype_mismatch
- `sc-apic-guarded-effects-20261011/after-tests.log`: {"bounded_private_writer_variants":15,"dispatch_lowered":false,"fields":2,"indexed_private_storage_variants":13,"mode":"mismatch","nominal_authority_unchanged":true,"overrun_refused":true,"prototype_refused":true,"raw_observer_refused":false,"targets":1,"unknown_input_refused":true}
- `sc-apic-guarded-effects-20261011/after-tests/argument_escape_fixture-bindings.json`: write_effects.unattributed_by_reason.opaque_indirect_memory_effect=5
- `sc-apic-guarded-effects-20261011/after-tests/argument_escape_fixture-bindings.json`: write_effects.unattributed_write_sites[0].reason=opaque_indirect_memory_effect
- `sc-apic-guarded-effects-20261011/after-tests/argument_escape_fixture-bindings.json`: write_effects.unattributed_write_sites[1].reason=opaque_indirect_memory_effect
- `sc-apic-guarded-effects-20261011/static-tests.log`: Registration descriptor/object reads retain paired probes and residual writes; all mutable sets stay open: pass
- `sc-apic-guarded-effects-20261011/static-tests.log`: Static update uses copied source field effects; unknown writers remain open: pass
- `sc-apic-guarded-effects-20261011/static-tests.log`: Nested record/union initializer leaves and nested source stores retained: pass

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 657 regular files and read 188 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [sc-apic-guarded-effects-20261011.tar.gz.001.csv](sc-apic-guarded-effects-20261011.tar.gz.001.csv), [sc-apic-guarded-effects-20261011.tar.gz.002.csv](sc-apic-guarded-effects-20261011.tar.gz.002.csv), [sc-apic-guarded-effects-20261011.tar.gz.003.csv](sc-apic-guarded-effects-20261011.tar.gz.003.csv), [sc-apic-guarded-effects-20261011.tar.gz.004.csv](sc-apic-guarded-effects-20261011.tar.gz.004.csv), [sc-apic-guarded-effects-20261011.tar.gz.005.csv](sc-apic-guarded-effects-20261011.tar.gz.005.csv), [sc-apic-guarded-effects-20261011.tar.gz.006.csv](sc-apic-guarded-effects-20261011.tar.gz.006.csv), [sc-apic-guarded-effects-20261011.tar.gz.007.csv](sc-apic-guarded-effects-20261011.tar.gz.007.csv), [sc-apic-guarded-effects-20261011.tar.gz.008.csv](sc-apic-guarded-effects-20261011.tar.gz.008.csv), [sc-apic-guarded-effects-20261011.tar.gz.009.csv](sc-apic-guarded-effects-20261011.tar.gz.009.csv).
