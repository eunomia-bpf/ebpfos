# Reloading the runner kept its imported cache policy old

Reloading a Python orchestration module does not reload the modules it imports.
A completed-run handoff can therefore use new runner code with an old cache
class and save policy, even when the live snapshot is transferred correctly.

## What happened

On 2026-10-10, [5d6b7a9b](https://github.com/eunomia-bpf/ebpfos/commit/5d6b7a9b)
recorded the [cache-policy reload control](../history/wk-runs/wk-20261010T103220Z-cache-reload.md)
and its [CSV](../history/wk-runs/wk-20261010T103220Z-cache-reload.csv).
The real handoff reloaded `run.py`, but its already imported `cache` module
still supplied the old class. A fixture that updated the module file reproduced
this: before repair the class remained identical and the one-test control failed.

Reloading `cache` before `run` at the existing completed-baseline boundary
obtained a fresh class and retained the transferred runner state. All 27 host
cache/controller tests passed. The new class saved and read a synthetic
8,388,607-byte saturated log, preserving its bytes and explicit ENOSPC label.
Raw `results/wk-20261010T103220Z/cache-reload-control/` retains before/after
logs, sources and result data. No compiler call or KVM load ran. The active
replay was neither restarted nor hot-reloaded; its own timer and verdicts
remain observations of its actual loaded code.

The October 11 [whole-image publication recurrence and CSV](../history/wk-runs/wk-20261011T002309Z-publication-recovery.md) exposes the same imported-dependency boundary during retention. After a successful named-body audit, the new publisher requested a helper from the watcher's older `retention` module; both publication and the exception handler failed, exiting the sole watcher. `results/wk-20261011T002309Z/batch-failure.json.gz` retains the actual ImportError. A host control reproduces it with the previous publisher and an already imported helper-less module. Publication now reloads the stateless dependency when that helper is absent; seven focused and 136 working-checkout host tests pass. Saved verdicts require no repeated KVM load. The original 5,689.595804-second snapshot remains incomplete and excludes recovery; it is not a completed incremental timing.

## Root cause

Python retains imported module objects when their importer is reloaded.
Correct live-state transfer answers which snapshot is used, but does not
establish which dependency implementation supplies the next cache policy.
[The failed control and actual handoff repair](https://github.com/eunomia-bpf/ebpfos/commit/5d6b7a9b).

## Options and trade-offs

- Reload only the runner. This costs little and preserves its state, but the
  measured control retains the old policy and cannot exercise the intended
  new limited-log behavior.
- Reload the dependency before its importer at the completed-run boundary.
  This needs a small orchestration change and dependency-specific control;
  it adopts the repaired policy without changing live workers or compiler
  inputs. It does not retroactively update an active measurement.
- Restart the process. This also refreshes imports, with process setup and
  explicit snapshot-transfer effort; restarting an active replay would interrupt
  its timing recipe and need to be reported as another attempt.

These choices affect offline experiment orchestration, not Linux behavior,
stock verifier semantics or a runtime code cache. Synthetic log retention is
not admission evidence, and no end-to-end speed benefit was measured. The
boundary preserves [design P9 and Measurement](../../docs/design.md).

## Decision and rule location

[single_pass_benchmark.py](../../tools/eval/whole_image/single_pass_benchmark.py)
reloads `cache` before `run` after baseline completion, with no live workers.
The regression is `test_cli_reload_refreshes_cache_policy_before_new_runner`
in [test_cache.py](../../tools/eval/whole_image/test_cache.py).
[CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest operation and execution evidence;
the linked analysis distinguishes the host control from the active replay.

## Notice it early

Exercise the actual handoff with an already imported old dependency, update
its module file, and verify the new class and relevant policy behavior as well
as transferred state. Keep code adoption and measured operation counts separate.

## Related lessons

[CLI module identity and state](python-main-module-state.md),
[offline evidence cache validity](offline-cache-validity.md),
[interrupted replay requests](interrupted-replay-request.md).

## Reporting-helper adoption recurrence (October16)

The [scheduler watcher adoption/CSV](../history/wk-runs/wk-sched-compiler-refresh-20261016T084732Z/watcher-adoption.md) finds that the long-lived serial watcher imported module_inputs during its predecessor's publication, before the on-demand report wording landed. The retained old reader still emits whole-module waiting; the pushed current helper says to link newly verified functions independently. Updating the file does not replace an already imported callable. Only the idle watcher is restarted on the identical current state; compiler controller PID/start time and state bytes stay unchanged, and no active compiler/KVM run restarts. This prevents stale reporting text without claiming an observed verdict regression or new admission. Helper sources, process observations and the reader remain compressed under `results/wk-sched-compiler-refresh-20261016T084732Z/watcher-adoption/`. Adopt updated helpers at a completed boundary, or restart only an idle supervisor while explicitly retaining its active child; do not equate source-file replacement with live code adoption.
