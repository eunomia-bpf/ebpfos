# Experiment caches had to retain the actual stock evidence

An offline compiler/admission cache can save substantial repeated work, but must not reuse a verdict after the loaded code, real callees, verifier image or measurement protocol changed.

## What happened

[6243b3af](https://github.com/eunomia-bpf/ebpfos/commit/6243b3af), 2026-10-09, adds content-based stage and stock-load reuse. [WK history](../history/2026-10-10-wk-whole-kernel-rounds.md) records keys over actual inputs/binaries, real loaded ELF, image/BTF, loader and protocol; failed transient preparations are not reused. It preserves complete cached raw triplets and audits named successes and closure fixed points. Earlier shared-input changes in [canonical round notes](../history/m2-busybox-set-canonical-round-notes.md) invalidated 71 retry cases before codegen.

On 2026-10-10, inspection found that the CLI watcher called the timing helper
from `__main__`, while the helper imported a second `run` module. The imported
module initialized its own `CACHE = None`, so the helper returned without
consuming the queued single-pass marker. The fix passes the active module and
also resolves the existing watcher's one-argument handoff to `__main__`; it
preserves the in-flight compiler snapshot. Evidence:
`results/wk-20261010T001808Z/benchmark-entrypoint-control.json.gz` and
`test_cli_benchmark_uses_live_main_cache_instead_of_second_import` in
`experiments/wk-whole-kernel/test_cache.py`. The control is Python orchestration
only; it does not establish KVM admission or whole-image timing.

A saved-full-report layout control found that appending timing to the expanded
cause table made 804 words and 42 lines, exceeding the publication helper's
one-page limit. Timing now shares the existing cache paragraph; examples and
idiom/diagnostic breakdowns remain in the compressed summary, while the page
retains cause ranks and named blockers. The control, including its explicitly
synthetic timing inputs, is
`results/wk-20261010T001808Z/report-layout-control.json.gz`. It anticipates a
publication failure; it does not claim the still-running replay completed.

## Root cause

Inference: recipe labels or previous idiom matches would miss changed applicability or real dependency bodies. This is a reuse design risk addressed by the recorded cache, not a claim that every wrong-key scenario occurred.

## Options and trade-offs

No cache is simple but repeats parsing, codegen and guests at high resource cost. Label-based reuse is cheap and can misattribute stale results. Actual-input reuse with retained raw evidence costs hashing/storage and invalidation work, fits P9, and does not change stock verification. This is an offline experiment cache; a private runtime code cache remains prohibited. Benchmark speedups need actual operations/times, not cache-hit counts alone.

## Decision and rule location

[Design Measurement](../design.md) reuses unchanged content; [AGENTS.md](../../AGENTS.md) excludes a project-specific runtime code cache and redundant provenance gates.

## Notice it early

Change a pass, callee, image or log protocol independently and confirm only valid unchanged evidence is reused. Missing/killed outputs stay missing until measured.

## Related lessons

[guest output attribution](guest-output-attribution.md), [stale output files](stale-output-files.md), [duplicate image batches](duplicate-image-batches.md).
