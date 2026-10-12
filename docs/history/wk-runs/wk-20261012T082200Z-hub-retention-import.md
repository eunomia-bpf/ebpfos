# Hub publication cleanup import repair

Raw: `results/wk-20261012T082200Z/hub-retention-import/`. [CSV extract](wk-20261012T082200Z-hub-retention-import.csv).

The actual hub watcher log records `ImportError: cannot import name 'retire_published_payload' from 'retention'` after the completed b6b1bfdd scoped result and its analysis/CSV publication. The imported path belongs to the frozen compiler snapshot under `.build/wk-hub-checks/20261012T110811765505Z/sources/`. The board's verdicts remain valid; only cleanup and the watcher's completion bookkeeping fail. This is host orchestration evidence, with no new KVM admission claim.

Cleanup now loads the live controller's `retention.py` by file path under a separate module name. Frozen compiler/report dependencies remain untouched. The retained source and 22-test log cover a stale imported module plus a failing frozen file on `sys.path`, actual consumed-result survival, publication failures, and existing hub behavior. All pass. The full controller PID 1990491 and hub watcher PID 2042442 remain running; full preparation has passed 20,800/21,577 units, with admission/closure pending. The next affected pushed check uses the repair automatically.

No canonical asset is copied, compiler/verifier semantics or guest limits change, or active full-run data is retired. Published scoped payload retirement remains conditional on the existing successful analysis/CSV push.
