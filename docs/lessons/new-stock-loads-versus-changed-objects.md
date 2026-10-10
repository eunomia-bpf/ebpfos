# New stock loads included unchanged objects excluded from verdict reuse

A cache miss counts a new stock load, not necessarily a changed compiled object. In the completed incremental comparison, transient-result exclusions made unchanged objects return to KVM; equating guest work with changed code would overstate the compiler's affected scope and misprice reuse. [Comparison analysis](../history/wk-runs/wk-20261010T065157Z-comparison.md).

## What happened

On 2026-10-10 [8259d5bd](https://github.com/eunomia-bpf/ebpfos/commit/8259d5bd58859c9d032c8a63d67ee021fa730d99) published the completed `065157` one-plugin replay against frozen `035509`. It reused 13,397 exact stock records and sent 631 misses to KVM: 428 loaded objects differed, while 203 unchanged objects were excluded from reuse after `ENOSPC`. All 203 repeated the same errno and named own-body status: eleven admissions and 192 unchecked roots. The retained hash/cache/verdict join is `results/wk-20261010T065157Z/verdict-miss-breakdown.json.gz`; the [35,720-byte CSV](../history/wk-runs/wk-20261010T065157Z-comparison.csv) records the breakdown. Test entries were not executed.

The replay held 27 other artifacts, pass order and canonical IR/BTF/image fixed while changing `loop-counts.so`, which supplies two passes. It took 2,442.687 seconds through the first report/audit/publication/cleanup, excluding the later timing annotation publication. This is one busy-host measurement, not typical rule-change latency or an isolated heuristic's cost. Its diagnostic variant has net 0/+6/0 original compile/own-body/closure changes; the canonical current-plugin headline remains 13,875/2,840/2,639. [Scope, actual phase clocks and named changes](../history/wk-runs/wk-20261010T065157Z-comparison.md).

## Root cause

The cache deliberately did not reuse these `ENOSPC` results. The saved join distinguishes unchanged bytes from reuse eligibility; inference that every miss reflected compiler output change would conflate those facts. An errno also does not erase named global successes or establish a rejection of roots never checked. The report does not isolate the underlying cause of every `ENOSPC`, and this lesson does not assign one. [Actual join and counts](../history/wk-runs/wk-20261010T065157Z-comparison.md).

## Options and trade-offs

Counting guest loads is cheap and measures actual transport/verifier work, but cannot count changed code. Joining exact objects, hit flags and named outcomes costs host audit effort and preserves that distinction without extra guest runs. Reusing every terminal errno would save work but could fossilize a transient preparation/log outcome; excluding it costs repeated KVM work even when bytes match. Discarding the earlier evidence would hide eleven named admissions. None of these reporting/cache choices changes Linux semantics, verifier budgets or acceptance rules. Actual-input reuse fits [Design Measurement](../design.md); runtime code caches remain prohibited. Speedup claims need comparable full timings, not hit/miss counts alone.

## Decision and rule location

Keep changed-object, cache-miss, whole-load and named-function fields separate, retaining actual stock triplets. The [comparison analysis and CSV](../history/wk-runs/wk-20261010T065157Z-comparison.md) record the measured distinction; [Design Measurement](../design.md) owns unchanged-content reuse and [AGENTS.md](../../AGENTS.md) owns honest evidence. This adds no product identity gate or verifier exception.

## Notice it early

Before explaining an incremental runtime, partition new loads by byte change and reuse exclusion, then compare each named verdict against the frozen baseline. Check that reused plus new loads equals actual load records and that unchecked roots stay unchecked. The [comparison extract](../history/wk-runs/wk-20261010T065157Z-comparison.csv) preserves those categories and the six named admissions without claiming six complete closures.

## Related lessons

[Offline cache validity](offline-cache-validity.md), [named global attribution](global-verification-attribution.md), [partial cohort scope](partial-stock-cohort-scope.md), [verifier log capacity](px2-verifier-log-capacity.md), [measurement identities](measurement-identity-drift.md).
