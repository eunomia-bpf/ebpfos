# Importing the CLI module duplicated its live orchestration state

A Python entrypoint running as __main__ and a helper importing its file by module name can create distinct module instances. A helper reading globals from the second instance may silently observe default state instead of the live orchestration job.

## What happened

On 2026-10-10 [0c524a8f](https://github.com/eunomia-bpf/ebpfos/commit/0c524a8f) found that WK’s timing helper imported a second `run` module with `CACHE = None`. It returned without consuming the queued single-pass marker. The repair passes the active module and resolves the existing watcher’s one-argument call to the matching `__main__`, retaining the in-flight compiler snapshot. Evidence: `results/wk-20261010T001808Z/benchmark-entrypoint-control.json.gz` and `test_cli_benchmark_uses_live_main_cache_instead_of_second_import` in [test_cache.py](../../tools/eval/whole_image/test_cache.py).

This was a Python orchestration control. It establishes neither KVM admission nor completed whole-image timing; this workstream did not rerun it.

On 2026-10-10 [6e34a786](https://github.com/eunomia-bpf/ebpfos/commit/6e34a786), the terminal compilation cache was added while the sole CLI still held its earlier `compile_all` function. The replay helper now reloads orchestration only after the baseline completes, explicitly transfers the live cache/snapshot to the fresh runner, and transfers its final cache state back even on failure. Frozen compiler artifacts and pass order remain the replay inputs. Host coverage is `test_completed_cli_hands_snapshot_to_fresh_runner_and_recovers_its_state`; actual baseline-to-replay handoff remains pending. [Analysis/CSV](../history/wk-runs/wk-20261010T035509Z-terminal-reuse.md) and `results/wk-20261010T035509Z/terminal-compile-reuse/tests.txt.gz` retain 90 passing tests.

The distinct [import-resolver mock lesson](mock-import-resolver-self-interference.md) records the first fixture's setup failure. That failure belongs to test construction, not to production state handoff or guest execution.

The distinct [dependent cache-policy reload lesson](runner-reload-kept-old-cache-policy.md)
records the later control where correct state transfer still retained an old
imported class. Its synthetic log and 27 host tests supply no active-replay
policy adoption or completed timing claim.

The 2026-10-11 [WK source/library readback](../history/wk-runs/wk-20261011T145603Z-watch-readback.md) repeats the live-versus-imported-state distinction with a changed recipe. A fresh diagnostic import selected the newly landed matching-L1 libbpf default for the old active image and failed with `FileNotFoundError` before compilation/KVM. The active frozen driver's successful command instead linked the canonical archive; its hash matched the saved prepared context. The corrected diagnostic explicitly selected that recorded archive locally, then removed the override to check the queued image's existing matching archive. Raw original/reproducer sources, failure and corrected readback remain under `results/wk-20261011T145603Z/watch-readback/`, with an adjacent committed CSV. Fresh recipe state is not evidence of the active process's selected library. This repair neither hot-reloads the watcher nor adds a production fallback, and library presence supplies no transport/admission claim.

## Root cause

The running CLI and imported file had different module identities and therefore different global cache state.

## Options and trade-offs

Importing the runner by name is convenient but duplicates state for a CLI entrypoint. Passing the live runner/cache explicitly requires a small interface change and avoids that hidden dependency; resolving an already-running caller preserves its expensive snapshot. Rebuilding or restarting the whole compiler job would cost more and change the timing recipe unnecessarily. None of these orchestration choices alters Linux semantics or stock verification, and replay speed must still be measured separately.

## Decision and rule location

The WK orchestration helper owns the live runner handoff; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest evidence and resource discipline. [Design Measurement](../../docs/design.md) requires actual incremental operations and durations.

## Notice it early

Exercise the helper from the real CLI identity with a pending marker, rather than testing only an imported runner. Verify that it uses the active cache and consumes the marker.

## Related lessons

[offline cache validity](offline-cache-validity.md), [test snapshot runtime fixtures](test-snapshot-runtime-fixtures.md), [duplicate image batches](../../docs/dev/lessons/duplicate-image-batches.md).
