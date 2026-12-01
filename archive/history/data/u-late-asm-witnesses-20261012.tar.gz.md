# u-late-asm-witnesses-20261012.tar.gz

Recorded 2026-10-10 from `results/u-late-asm-witnesses-20261012.tar.gz`. Run date 2026-10-12 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/u-imports/late-asm-witnesses-20261012.md](../../archive/experiments/u-imports/late-asm-witnesses-20261012.md):

> Raw `results/u-late-asm-witnesses-20261012/` retains compressed build/guest/load
> logs and `source-and-products.tar.gz`. The first native baseline accidentally
> included the live header because quoted includes search the test's directory
> before `-I`; copying the same test into each isolated tree repairs that recipe.
> A subsequent native build began before that setup completed and failed because
> its output directory had moved. Both preparation failures are retained. The
> initial native fixture lacked its LLVM debug-version flag; the final fixture
> sets it, emits without that warning, and repeats the native execution.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-late-asm-witnesses-20261012/before-recipe-completion-native-builder.log.gz`: clang++-18: error: linker command failed with exit code 1 (use -v to see invocation)
- `u-late-asm-witnesses-20261012/before-debug-version-baseline-native-link.log.gz`: clang++-18: error: linker command failed with exit code 1 (use -v to see invocation)
- `u-late-asm-witnesses-20261012/before-debug-version-baseline-native-object.log.gz`: warning: ignoring debug info with an invalid version (0) in /workspaces/repository/.build/u-late-asm-witnesses/native/baseline-late-after.bc
- `u-late-asm-witnesses-20261012/WK-bounded-writers.json.gz`: current.own_body_admitted=0
- `u-late-asm-witnesses-20261012/baseline-host.log.gz`: INITIALIZER_WITNESS_FAILED check=145
- `u-late-asm-witnesses-20261012/baseline-native-link.log.gz`: clang++-18: error: linker command failed with exit code 1 (use -v to see invocation)
- `u-late-asm-witnesses-20261012/baseline-native-source.log.gz`: INITIALIZER_WITNESS_FAILED check=147

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 120 regular files and read 54 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-late-asm-witnesses-20261012.tar.gz.001.csv](u-late-asm-witnesses-20261012.tar.gz.001.csv).
