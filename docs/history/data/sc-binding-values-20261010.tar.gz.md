# sc-binding-values-20261010.tar.gz

Recorded 2026-10-10 from `results/sc-binding-values-20261010.tar.gz`. Run date 2026-10-10 (name); lane SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/sc-static-calls/BINDING-VALUES-20261010.md](../../../experiments/sc-static-calls/BINDING-VALUES-20261010.md):

> Key CSV. Raw:
> `results/sc-binding-values-20261010.tar.gz` (`reference_probe.cpp`, selected
> inputs, `reference-query-final.json`, `static-tests-final.log`, `static-controls-final/`,
> `indirect-tests.log`, `indirect-controls/`, `codegen-counts.json`, `bound.o`,
> `codegen.txt`, build logs and frozen source). Failed discovery/expectation checks
> and the metadata-losing intermediate IR are retained. LLVM 18.1.3; canonical
> IR/BTF read in place. WK `132432` remains **2,904 admitted / 2,696 complete**;
> clock is still first in the saved ranking.

Recorded command/input/tool observations:

- `sc-binding-values-20261010/clang-version.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `sc-binding-values-20261010/commands.txt`: Build: sh tools/componentizer/static_calls/build.sh .build/sc-binding-values-20261010/static-calls.so
- `sc-binding-values-20261010/commands.txt`: Static: python3 tools/componentizer/static_calls/test.py --plugin .build/sc-binding-values-20261010/static-calls.so --out results/sc-binding-values-20261010/static-controls-final

Observed results (source statements, including failed attempts):

- `sc-binding-values-20261010/checks.json`: read_only_failure=metadata kind interning; fixed
- `sc-binding-values-20261010/checks.json`: rebind_failure=deleteBody removed metadata; fixed
- `sc-binding-values-20261010/build-final.log`: In file included from /workspaces/repository/tools/componentizer/static_calls/pass.cpp:6:
- `sc-binding-values-20261010/build-fixed.log`: In file included from /workspaces/repository/tools/componentizer/static_calls/pass.cpp:6:
- `sc-binding-values-20261010/build.log`: In file included from /workspaces/repository/tools/componentizer/static_calls/pass.cpp:6:
- `sc-binding-values-20261010/static-tests.log`: Initialized key/value reads stay paired; key stores and unknown public inputs remain open: pass
- `sc-binding-values-20261010/static-tests.log`: Static update uses copied source field effects; unknown writers remain open: pass
- `sc-binding-values-20261010/static-tests.log`: Nested record/union initializer leaves and nested source stores retained: pass

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 467 regular files and read 179 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- sc-binding-values-20261010/selected-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [sc-binding-values-20261010.tar.gz.001.csv](sc-binding-values-20261010.tar.gz.001.csv), [sc-binding-values-20261010.tar.gz.002.csv](sc-binding-values-20261010.tar.gz.002.csv), [sc-binding-values-20261010.tar.gz.003.csv](sc-binding-values-20261010.tar.gz.003.csv), [sc-binding-values-20261010.tar.gz.004.csv](sc-binding-values-20261010.tar.gz.004.csv), [sc-binding-values-20261010.tar.gz.005.csv](sc-binding-values-20261010.tar.gz.005.csv), [sc-binding-values-20261010.tar.gz.006.csv](sc-binding-values-20261010.tar.gz.006.csv), [sc-binding-values-20261010.tar.gz.007.csv](sc-binding-values-20261010.tar.gz.007.csv), [sc-binding-values-20261010.tar.gz.008.csv](sc-binding-values-20261010.tar.gz.008.csv).
