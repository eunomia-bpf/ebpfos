# Two unbounded option values produced different cache recipes

An orchestration option can select the same inventory with two Python values while the cache hashes those values differently. A diagnostic replay that substitutes its own representation for the actual CLI recipe can therefore miss a valid cache entry before measuring the intended restore.

## What happened

On 2026-10-10 [874ed400](https://github.com/eunomia-bpf/ebpfos/commit/874ed400) published the [unchanged compilation restore](https://github.com/eunomia-bpf/ebpfos/blob/83659f1e/docs/history/wk-runs/wk-20261010T035509Z-compile-reuse.md) and [CSV](https://github.com/eunomia-bpf/ebpfos/blob/83659f1e/docs/history/wk-runs/wk-20261010T035509Z-compile-reuse.csv). Its first preflight used `limit=None`; the active batch CLI recorded `limit=0`. Both mean unbounded inventory selection in this caller, but their extraction cache-recipe hashes differ. A second preflight encountered the directory left by the first. Both stopped before timing and ran neither compiler nor KVM.

The corrected caller reused the actual recorded option and its own existing directory. The measured host phase restored all 21,322 original/auxiliary outcomes in 579.305 seconds with sixteen workers and matched every frozen row. The callback forbidding compiler execution was never reached; all reached stages reused cached records, including 14,414 backend outcomes. `results/wk-20261010T035509Z/warm-compile-reuse/` retains `preflight-failures.json.gz`, `control.initial.py.gz`, the actual control and result/operation records. This is unchanged host restore, not changed-rule end-to-end latency or admission.

## Root cause

The diagnostic caller used a different serialized option representation from the batch's actual recipe. The failed preflight and corrected reuse support this cache miss; there is no stale-verdict reuse or compiler semantic regression. The second failure is leftover diagnostic-directory state, not another cache-key cause.

## Options and trade-offs

Reusing the exact recorded CLI representation avoids this observed miss with little orchestration effort. Canonicalizing equivalent options could improve hit rate but requires auditing their semantics across callers and changing key construction; that was not the repair measured here. Permitting compiler fallback would finish a diagnostic but no longer isolate unchanged restore or preserve its no-compiler claim. Leaving the mismatch is cheap and adds unnecessary work or failure. These choices affect host effort and measurement cost, leaving Linux behavior and unchanged stock verifier semantics intact and fitting [Design P9/Measurement](../../docs/design.md). Cache-hit counts alone do not establish full-run speed.

## Decision and rule location

The retained control uses the active batch's actual recipe. [WK orchestration](../../tools/eval/whole_image/run.py) owns options/cache operations; [Design Measurement](../../docs/design.md) owns phase scope. [CONTRIBUTING.md](../../CONTRIBUTING.md) still forbids a private runtime code cache; this is offline experiment reuse without a new product provenance gate.

## Notice it early

Compare the recorded CLI arguments with the values passed by a direct Python caller before starting the timer. Inspect cache operation counts and retain preflight failures separately; a no-compiler control must stop on a miss rather than silently warming a variant. Clean or intentionally reuse its own diagnostic directory without touching another workstream's output.

## Related lessons

[Offline cache validity](offline-cache-validity.md), [Python main-module state](python-main-module-state.md), [stale output files](stale-output-files.md), [partial stock phase scope](partial-stock-cohort-scope.md), [interrupted replay](interrupted-replay-request.md).
