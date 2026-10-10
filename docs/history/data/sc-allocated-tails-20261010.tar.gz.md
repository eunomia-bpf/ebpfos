# sc-allocated-tails-20261010.tar.gz

Recorded 2026-10-10 from `results/sc-allocated-tails-20261010.tar.gz`. Run date 2026-10-10 (name); lane SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/sc-static-calls/ALLOCATED-TAILS-20261010.md](../../../experiments/sc-static-calls/ALLOCATED-TAILS-20261010.md):

> Raw: `results/sc-allocated-tails-20261010/`, compressed as
> `results/sc-allocated-tails-20261010.tar.gz` (`probe.cpp`, `source-before.csv`,
> `source-after.csv`, source logs, `delta.json`, `checks.json`, build/control logs,
> `command.json`, `compiler.txt`). Canonical IR/BTF are referenced in place.
> LLVM 18 source-type controls and the existing dispatch control pass;
> discovery preserves the control's bitcode byte for byte. Initial control
> failures and minimal API reproductions are retained with the
> dead-arm,
> LLVM enum and
> BTF union lessons.
> Publication also retains the recovered shared-index collision in `staging-collision.json`.

Recorded command/input/tool observations:

- `sc-allocated-tails-20261010/compiler.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `sc-allocated-tails-20261010/overflow-enum-invalid.log`: .build/sc-flexible-effects-20261010/overflow-enum-invalid.cpp:2:33: error: no member named 'NeverOverflows' in 'llvm::ConstantRange'
- `sc-allocated-tails-20261010/old-tests-new-pass.log`: local assertion 16 failed
- `sc-allocated-tails-20261010/controls-invalid-union.log`: Descriptor stores retain all 10 bytes: data span excludes callback effects; short, crossing and callback-overlay spans keep writes; source attributes retained: pass
- `sc-allocated-tails-20261010/candidate-controls.log`: Native fixed-array elements and first flexible-tail element identify containers; bounds and nominal identity remain separate: pass
- `sc-allocated-tails-20261010/candidate-controls.log`: Descriptor stores retain all 10 bytes: data span excludes callback effects; short, crossing and callback-overlay spans keep writes; source attributes retained: pass
- `sc-allocated-tails-20261010/old-tests-new-pass.log`: Mixed inaccessible writes retain source reads; both prefetch intents are non-writers; ordinary, argument, global and bundled writes remain: pass
- `sc-allocated-tails-20261010/old-tests-new-pass.log`: Native SysV varargs descriptor extents retain callback overlays, reads and overruns; unsupported source ABIs remain open; intrinsics/attributes preserved: pass
- `sc-allocated-tails-20261010/old-tests-new-pass.log`: Complete duplicate native records retain all initializer/store/partial-write producers; prototype, qualifier, offset and name differences stay separate: pass

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 34 regular files and read 26 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [sc-allocated-tails-20261010.tar.gz.001.csv](sc-allocated-tails-20261010.tar.gz.001.csv).
