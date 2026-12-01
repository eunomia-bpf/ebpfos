# New stock loads included unchanged objects excluded from verdict reuse

A cache miss counts a new stock load, not necessarily a changed compiled object. In the completed incremental comparison, transient-result exclusions made unchanged objects return to KVM; equating guest work with changed code would overstate the compiler's affected scope and misprice reuse. [Comparison analysis](../history/wk-runs/wk-20261010T065157Z-comparison.md).

## What happened

On 2026-10-10 [8259d5bd](https://github.com/eunomia-bpf/ebpfos/commit/8259d5bd58859c9d032c8a63d67ee021fa730d99) published the completed `065157` one-plugin replay against frozen `035509`. It reused 13,397 exact stock records and sent 631 misses to KVM: 428 loaded objects differed, while 203 unchanged objects were excluded from reuse after `ENOSPC`. All 203 repeated the same errno and named own-body status: eleven admissions and 192 unchecked roots. The retained hash/cache/verdict join is `results/wk-20261010T065157Z/verdict-miss-breakdown.json.gz`; the [35,720-byte CSV](../history/wk-runs/wk-20261010T065157Z-comparison.csv) records the breakdown. Test entries were not executed.

The replay held 27 other artifacts, pass order and canonical IR/BTF/image fixed while changing `loop-counts.so`, which supplies two passes. It took 2,442.687 seconds through the first report/audit/publication/cleanup, excluding the later timing annotation publication. This is one busy-host measurement, not typical rule-change latency or an isolated heuristic's cost. Its diagnostic variant has net 0/+6/0 original compile/own-body/closure changes; the canonical current-plugin headline remains 13,875/2,840/2,639. [Scope, actual phase clocks and named changes](../history/wk-runs/wk-20261010T065157Z-comparison.md).

The completed post-cache `103220` replay repeats this distinction: 13,701 reused verdicts and 336 new loads partition into 258 changed and 78 unchanged misses. All 78 unchanged misses again have failed rc, load-stage errno 28 and saturated 8-MiB-minus-one-byte logs; three named admissions and 75 unchecked roots are unchanged. The actual 35.10-minute timer predates the cache-module refresh repair in `5d6b7a9bb`; its 122 limited-record hits do not establish that its old in-memory class saved new limits. One successful new load retains errno 22 with rc 0: classify failure from rc before interpreting saved errno. The [comparison and adjacent CSV](../history/wk-runs/wk-20261010T103220Z-comparison.md) retain actual object, hit, rc, errno and named-status joins; no new guest calls were made for extraction.

## Root cause

The later [51d4eca1](https://github.com/eunomia-bpf/ebpfos/commit/51d4eca1c49830151b6004f9f336d3e67f435842) repair on the same date changes that reuse policy for the specifically observed saturated load logs. Its host control imports 203 actual stock triplets in 74.839 seconds and reuses all 203 through the ordinary path in 113.781 seconds, with zero compiler/KVM calls. All object/triplet bytes match; eleven own-body admissions, 192 unchecked roots, zero successful whole loads and zero complete logs remain. The 93-test discovered host suite passes after a retained initial invocation named three nonexistent modules. This subset reuse is neither a new admission nor a completed post-fix whole-image timing. [Analysis and adjacent CSV](../history/wk-runs/wk-20261010T065157Z-limited-verdict-reuse.md).

The cache deliberately did not reuse these `ENOSPC` results. The saved join distinguishes unchanged bytes from reuse eligibility; inference that every miss reflected compiler output change would conflate those facts. An errno also does not erase named global successes or establish a rejection of roots never checked. The report does not isolate the underlying cause of every `ENOSPC`, and this lesson does not assign one. [Actual join and counts](../history/wk-runs/wk-20261010T065157Z-comparison.md).

The post-cache follow-up confirms absence of all 138 eligible new capacity-limited records (60 changed objects and 78 unchanged), with no killed-loader exclusions. The fresh cache class imports their actual stock triplets in 75.563 seconds; separate byte/key/subprogram readback takes 62.212 seconds. Four admitted roots, 134 unchecked roots and zero successful whole loads remain unchanged. Its private host manifests preserve the completed parent's timing/counters, and no payloads or canonical inputs are restored. [Import analysis and 74,123-byte CSV](../history/wk-runs/wk-20261010T103220Z-limited-import.md). This repairs future reuse, not the already completed 35.10-minute measurement.

The completed 2026-10-10 `132432` [named delta](../history/wk-runs/wk-20261010T132432Z-delta.md), published in [88b2261f3](https://github.com/eunomia-bpf/ebpfos/commit/88b2261f3), records 14,021 exact reused and 54 fresh stock loads and a final cache clock of 7,493.101148 seconds. It also populates a new standalone-unit context cache and changes multiple compiler artifacts, so neither 54 fresh loads nor +38 own-body/+37 closed originals isolates one rule's effect or latency. The earlier 7,185.343470-second pre-report cache clock has a different endpoint. The [adjacent CSV](../history/wk-runs/wk-20261010T132432Z-delta.csv) retains all 20,965 joined original names, with no losses; entries are never executed. Canonical IR/BTF/image stayed fixed and no memory-model arm ran.

The subsequent [frozen `152947` replay start](../history/wk-runs/wk-20261010T152947Z-start.md) has zero changed input keys and exactly one replacement compiler artifact, `loop-counts.so`, holding the other artifacts and pass order fixed. It is active at this review's source cutoff and changes two passes supplied by that plugin, rather than one isolated heuristic. Its actual completed elapsed time, affected objects, fresh loads and named gains/losses remain unmeasured here. Preparing the controlled comparison costs orchestration and retained baseline artifacts, without changing Linux code semantics or verifier budgets; it fits [Design's incremental measurement](../../docs/design.md). An invocation identity establishes what started, not that it finished quickly. This recurrence adds no product identity gate or new cache policy.

Later on 2026-10-10 [0b046918b](https://github.com/eunomia-bpf/ebpfos/commit/0b046918bdc19d7520d5e5970a92e68025566962)
invalidated that initial comparison: the live assembly preparer added eleven
helper bodies after restoration. The replay stopped before KVM; the paragraph
above records the earlier start boundary, not a completed controlled replay.
Changed prepared IR correctly produces cache misses, but those misses cannot
be attributed solely to the replacement plugin. The repaired host control
restores baseline generated input; it supplies no new full replay clock or
admission. [Analysis and CSV](../history/wk-runs/wk-20261010T152947Z-prepared-input-repair.md),
[separate generated-input lesson](frozen-replay-used-live-assembly-catalog.md).

The completed corrected `155611` comparison, published on 2026-10-10 in
[dadfb9a52](https://github.com/eunomia-bpf/ebpfos/commit/dadfb9a52), retains
13,696 exact reused records, 379 fresh KVM loads and 253 reused limited
measurements. No changed-object count is inferred from the fresh-load count.
Its 1,520.383-second complete clock includes report/audit/publication; the
1,177.565-second earlier cache clock has a different endpoint. Independent
compilation and complete load-preparation operation totals also have distinct
scopes. The [named delta and CSV](../history/wk-runs/wk-20261010T155611Z-delta.md)
retain six own-body gains and `tk_xtime_add`'s own-body/closure loss, with no
closure gain. Net +5 admissions cannot hide that loss or replace the canonical
current-plugin headline. The two passes in one plugin and the earlier control's
different prepared baseline prevent isolated-heuristic or causal speedup claims.
Entries are never executed; missing dependencies remain unmeasured. This
completed clock still misses the few-minute target, without changing source
semantics, stock budgets or cache permission.

## Options and trade-offs

At the source cutoff for the next current-image run, the 2026-10-10 `162136`
[compiler checkpoint and CSV](../history/wk-runs/wk-20261010T162136Z-compiler-checkpoint.md),
published in [c9be9d7dc](https://github.com/eunomia-bpf/ebpfos/commit/c9be9d7dc87e254a2d0347deabdb69c3a8093fde),
has 21,320 terminal original/auxiliary rows: 13,964 original and 228 auxiliary
definitions emit BPF. The +32 original compile gains have no losses against
canonical `132432`; stock loads are still pending at this checkpoint. Six
changed compiler artifacts and eleven additional assembly auxiliaries prevent
attributing those gains to one rule. All 21,320 terminal keys miss even though
19,388 original input-unit hashes match. Stage reuse, terminal misses, input
changes and compilation gains have distinct meanings. Its 1,737.819-second
cache clock includes setup/preparation/compilation and excludes admission,
report/audit/publication: it is not completed incremental latency. Canonical
13,932/2,904/2,696 counts remain separate. No entry execution, memory-model arm
or BusyBox run occurred in this checkpoint. The alternatives remain actual
byte/stage joins with host effort, or cheap aggregate counts that cannot answer
the causal question; neither changes source semantics or stock permission.

Counting guest loads is cheap and measures actual transport/verifier work, but cannot count changed code. Joining exact objects, hit flags and named outcomes costs host audit effort and preserves that distinction without extra guest runs. Reusing every terminal errno would save work but could fossilize a transient preparation/log outcome; excluding it costs repeated KVM work even when bytes match. Discarding the earlier evidence would hide eleven named admissions. None of these reporting/cache choices changes Linux semantics, verifier budgets or acceptance rules. Actual-input reuse fits [Design Measurement](../../docs/design.md); runtime code caches remain prohibited. Speedup claims need comparable full timings, not hit/miss counts alone.

## Decision and rule location

Current WK orchestration caches these saturated logs as explicitly capacity-limited observations; short ENOSPC, open/info failures, interrupted/killed loaders and allocation failures remain uncached. Changing the loader or its log capacity changes the key. This retains evidence without inferring missing verdicts or modifying bytecode/verifier limits. [Actual decision and byte-preservation control](../history/wk-runs/wk-20261010T065157Z-limited-verdict-reuse.md). The earlier exclusion remains the cause of the measured 065157 misses; it is no longer the current blanket policy. Cleanup in [1c96c56c](https://github.com/eunomia-bpf/ebpfos/commit/1c96c56c75b286f848dfd953dde86d7a1cdf3462) removes only published generated control payloads after the analysis/extract is pushed, retaining compressed observations and the cleanup audit.

Keep changed-object, cache-miss, whole-load and named-function fields separate, retaining actual stock triplets. The [comparison analysis and CSV](../history/wk-runs/wk-20261010T065157Z-comparison.md) record the measured distinction; [Design Measurement](../../docs/design.md) owns unchanged-content reuse and [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest evidence. This adds no product identity gate or verifier exception.

## Notice it early

Before explaining an incremental runtime, partition new loads by byte change and reuse exclusion, then compare each named verdict against the frozen baseline. Check that reused plus new loads equals actual load records and that unchecked roots stay unchecked. The [comparison extract](../history/wk-runs/wk-20261010T065157Z-comparison.csv) preserves those categories and the six named admissions without claiming six complete closures.

## Related lessons

[Offline cache validity](offline-cache-validity.md), [named global attribution](global-verification-attribution.md), [partial cohort scope](partial-stock-cohort-scope.md), [verifier log capacity](px2-verifier-log-capacity.md), [measurement identities](measurement-identity-drift.md).
