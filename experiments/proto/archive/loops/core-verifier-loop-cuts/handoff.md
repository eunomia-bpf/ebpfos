# Core loops and runtime entry costs, 2026-10-13

Both requested questions already have measured answers. This report joins
those answers without repeating a prototype, refining loop-state storage or
starting a compiler or KVM run. [The small extract](handoff.csv) is reproduced
by `python3 handoff.py --out results/<readback>`.

## Core compiler answer

The retained completed WK `20261012T212637Z` summary records 197 loop-bound,
184 jump-complexity and another 73 verifier-limit failures. The table keeps
the earlier compiled-caller ranking alongside the later BusyBox-path counts.
Both counts overlap; neither predicts an isolated admission gain.

| Area / function | Compiled callers, WK `175901Z` | BusyBox paths, WK `212637Z` | Accepted transformation | Native/JIT comparisons |
|---|---:|---:|---|---:|
| Scheduler: `native_sched_clock` | 12,263 | 843 | Cut sequence retry; retain the earlier counter sample | 3,304 |
| Timekeeping: `ktime_get_coarse_real_ts64_mg` | 12,265 | 846 | Cut both retry loops; retain sampled floor and timestamp stores | 588 |
| Allocator: `pcpu_chunk_refresh_hint` | 12,264 | 847 | Inline two actual helpers; cut all three loops | 960 |
| List: `ftrace_lookup_ip` | 12,272 | 843 | Cut bucket traversal; retain first matching entry | 736 |
| Tree: `__radix_tree_lookup` | 12,269 | 844 | Cut restart and descent; retain both caller outputs | 640 |
| Tree: `xas_load` | 12,269 | 843 | Inline actual start helper; cut descent; retain cursor writes | 2,556 |
| List: `hash_contains_ip` | 12,267 | 843 | Cut both bucket walks; retain short-circuit exits | 4,728 |
| List: `__lookup_mnt` | 12,263 | 845 | Cut two-key traversal; retain first matching mount | 760 |

All sixteen one-/sixteen-call forms admit with the 1,000,000 processed
instruction limit unchanged. Their 14,272 comparisons have zero recorded
errors. Each original prototype runs native Linux source in a separate guest;
observation clones and stable original calls distinguish scripted retry
histories from later fresh calls. The generic C++ transformation returns
after the taken backedge's source effects and predecessor stores, then resumes
at that loop header. It preserves source completion and imposes no retry cap.
The [earlier readback](core-readback.md) links each experiment and explains
the source effects that must survive resumption.

These are accepted diagnostic forms with private source-access adapters.
All eight original WK bodies remain unadmitted in the retained later run.
Typed live objects, lifetime, locks and same-context compiled re-entry remain
product obligations. This readback checks committed case tables; six of
the eight original raw runs are no longer present at their recorded directory
or archive paths, and are explicitly marked unavailable in the extract.
Their earlier published analyses remain the execution evidence.

Source-bound recovery also has an answer: unfolding the proven 32-bit mask
admits [`hrtimer_bases_first`](../core-mask-unfold/README.md), which is already
admitted and closed in later WK. Its historical differential used one guest
and a different execution image, so it is excluded from the separate-guest
total above. The higher allocator blocker
[`pcpu_next_md_free_region`](../../../../../archive/experiments/proto/archive/loops/percpu-region-source-bound/README.md) affects
848 later BusyBox paths: both a capacity and a nonnegative initial-offset
bound admit its loop, but those are diagnostic caller facts, not an inferred
Linux-wide contract. Scalar block outlining alone failed the original
watermark/allocation controls; those failures remain in [analysis.md](analysis.md).

## RT answer

The [entry-count prototype](../../../../../archive/experiments/proto/archive/runtime/entry-drain-scaling/README.md) measures actual
compiled close, execution-record inspection and reopen functions:

| Entries / records | Close ns | Idle inspection ns | Reopen ns | Total ns | Total after held records complete ns |
|---:|---:|---:|---:|---:|---:|
| 8 | 220 | 80 | 210 | 510 | 520 |
| 32 | 770 | 200 | 770 | 1,740 | 1,780 |
| 128 | 2,980 | 640 | 3,010 | 6,620 | 6,760 |

These are medians of three loaded-copy medians, each from 101 trials.
The 128-entry idle total ranges 6,590–6,670 ns between copies. Close and
reopen each transact once per binding; inspection walks the record inventory.
Inlining exhausted 1,000,001 instructions; outlining the actual functions
with caller-checked BTF non-NULL arguments admits at 53,431 instructions.
All eight runtime functions receive independent named checks. This explains
why outlining helps repeated record predicates while scalar block outlining
did not remove unresolved core loops.

The readback opens the retained final compressed KVM archive in place:
native and compiled observations match byte-for-byte, all 13,635 observations
have zero errors, and all 24 compiled timing summaries reproduce exactly.
It also checks the three successful loads and refused NULL caller. Timings
exclude test-run transport, actual caller waiting, contention, rebinding and
retirement. Held entries are scripted pending records; the component has
128 binding records, rather than 128 independently loaded source functions.

## Evidence

This host readback's compressed script and result are in
`results/proto-core-rt-handoff-20261013/`; [handoff.csv](handoff.csv) extracts
its core and runtime observations. It reads WK's retained
`results/wk-history/wk-20261012T212637Z.tar.gz` and RT's
`results/proto-entry-drain-scaling-20261012-07.tar.gz`. Original prototype
READMEs retain their actual compiler/image identities and failed attempts.
There is no new execution claim, changed verifier budget, product change or
whole-image batch.
