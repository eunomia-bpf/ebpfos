# Ranked core loop results, 2026-10-12

The nine functions below answer the requested scheduler, timekeeping,
allocator and list/tree questions using existing measured prototypes. This
is a readback, with no new compilation or execution. The adjacent
[CSV](core-readback.csv) is reproduced by `python3 readback.py` from small
committed extracts; each original README identifies its raw KVM output,
compiler and verifier image. No memory-copy question or carried-state
encoding is repeated.

Ranks and overlapping compiled-caller counts come from the retained WK
`20261011T175901Z` [twenty-root priority table](../../../../../archive/experiments/proto/archive/loops/integer-parser-verified-steps/priority.csv).
They are recorded graph reach, not predicted isolated admission gains. WK's
later `20261012T115821Z` report has 190 infinite-loop and 179 jump-complexity
failures. These later totals do not update the earlier per-name ranking.

| Area | Function | Rank / compiled callers | Successful transformation | Completed native/JIT comparisons |
|---|---|---:|---|---:|
| Scheduler | `native_sched_clock` | 18 / 12,263 | Return at sequence-loop backedge; retain the counter read before the loop | 3,304 |
| Timekeeping | `hrtimer_bases_first` | 12 / 12,265 | Unfold at most 32 visits: each visit removes one set bit from a 32-bit mask | 8,192 |
| Timekeeping | `ktime_get_coarse_real_ts64_mg` | 13 / 12,265 | Return at both retry backedges; retain the sampled floor and prior output writes | 588 |
| Allocator | `pcpu_chunk_refresh_hint` | 14 / 12,264 | Inline the two real helpers, then cut all three loop backedges | 960 |
| List | `ftrace_lookup_ip` | 5 / 12,272 | Cut the bucket-walk backedge | 736 |
| Tree | `__radix_tree_lookup` | 6 / 12,269 | Cut restart and descent backedges; retain caller outputs | 640 |
| Tree | `xas_load` | 7 / 12,269 | Inline the real start helper, then cut descent; retain the full cursor | 2,556 |
| List | `hash_contains_ip` | 10 / 12,267 | Cut both bucket walks; retain short-circuit exits | 4,728 |
| List | `__lookup_mnt` | 16 / 12,263 | Cut the two-key bucket walk; retain the first matching mount | 760 |

All eighteen measured forms admit with the processed-instruction limit
unchanged at 1,000,000 and zero recorded comparison errors. Except for the
mask unfolding, each function has one-call and sixteen-call forms; each
primitive is independently verified. They preserve source completion rather
than impose a bound on retries or walk length. The source-mask bound was
manually established for that experiment; generic automatic recovery remains
open. Its admission uses canonical stock Linux and its execution uses a
separately identified L1 test image because canonical test-run returns -524.
For that mask experiment the native original and BPF form run on separate
private copies within one guest; it does not supply separate-guest evidence.

The other loop-cut prototypes execute against the original Linux code in
separate native/JIT guests, using private objects and recorded source access
histories. The clock history comparisons retain prior counter/floor samples;
fresh calls can legitimately observe newer time. Diagnostic source access
adapters leave typed live objects, lifetime, concurrency and compiled re-entry
open. These results establish neither admission of the original WK bodies
nor complete kernel execution.

Outlining scalar blocks alone did not admit `__zone_watermark_ok` or
`pgdat_balanced`; their outer-loop jump failures remain in the original
[analysis](analysis.md). Unfolding the proven three-visit inner allocation
loop also leaves the outer rejection. A caller-supplied 0–10 order admits
only a static, caller-checked body in the
[call-boundary control](../../../../../archive/experiments/proto/archive/native-abi/zone-order-call-boundary/README.md); that range
does not survive independent global verification and is not an all-caller
source fact. The original `hrtimer_active` and marked XArray outlining
controls also remain rejected. These are measured limitations, not remaining
reasons to rerun those same questions.

RT's [entry-count scaling](../../../../../archive/experiments/proto/archive/runtime/entry-drain-scaling/README.md) is measured:
compiled idle close/inspection/reopen totals are 510/1,740/6,620 ns for
8/32/128 bindings. The [later handoff](handoff.md) reproduces these timings
from retained compressed KVM output and distinguishes later WK blockers
from the historical caller ranking above.
