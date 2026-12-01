# sc-native-callback-effects-20261013.tar.gz

Recorded 2026-10-10 from `results/sc-native-callback-effects-20261013.tar.gz`. Run date 2026-10-13 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/NATIVE-CALLBACK-EFFECTS-20261013.md](../../archive/experiments/sc-static-calls/NATIVE-CALLBACK-EFFECTS-20261013.md):

> # Native callback effects
>
> Raw: `results/sc-native-callback-effects-20261013/` (compressed, retained).
> Key CSV.
>
> | Rule | Functions newly admitted | Differential test |
> |---|---|---|
> | Retain addressable-memory effects from the selected image's complete native bodies | 0 originals measured; on the five-hub target-closure path, next WK pending | 22 effect/refusal controls pass. Existing shared callback controls close ten fields after removing three imported false writers; `llvm-diff` finds no instruction/attribute changes. No KVM execution. |

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `sc-native-callback-effects-20261013/effects-test.log.gz`: test-memory-effects: /workspaces/repository/.build/sc-call-hubs-20261013/compiler/tools/componentizer/native_set/test_memory_effects.cpp:69: int main(int, char **): Assertion `module' failed.
- `sc-native-callback-effects-20261013/native-regressions.log.gz`: configured_count_mismatched_refusal PASS
- `sc-native-callback-effects-20261013/static-regressions.log.gz`: Void static NULL compiles as a no-op state; arguments, source NULL and binding identity survive republishing; non-void/open/non-nullable NULL selections refuse: pass
- `sc-native-callback-effects-20261013/static-regressions.log.gz`: Key mutation producers: atomic targets, full clears/copies, partial/unknown refusals and disjoint metadata controls: pass
- `sc-native-callback-effects-20261013/static-regressions.log.gz`: Typed lowering, permitted target selection, unpermitted/open refusals: pass
- `sc-native-callback-effects-20261013/native-regressions.log.gz`: missing_function_refusal PASS
- `sc-native-callback-effects-20261013/native-regressions.log.gz`: grammar_refusal PASS
- `sc-native-callback-effects-20261013/differential-preparation-failures.json.gz`: permission_error=PermissionError: [Errno 13] Permission denied: .build/sc-call-hubs-20261013/scalar-driver

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 37 regular files and read 34 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [sc-native-callback-effects-20261013.tar.gz.001.csv](sc-native-callback-effects-20261013.tar.gz.001.csv).
