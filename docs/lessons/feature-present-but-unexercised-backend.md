# A Search-capable server did not make grep use its index

A workload can produce correct output on a server that offers a feature while calling a different implementation path. Feature availability, service health and output equality do not establish engagement or performance of that feature.

## What happened

The [indexed-search follow-up](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-01-redis-afs-indexed-search-workload-reproduction.md) found that Redis 8.8.0 loaded Search and `FT._LIST` passed, but the current `afs fs <workspace> grep` route dispatched to `cmdFSGrep`, which scanned control-plane content. The older indexed backend was `cmdGrep`/`runFastGrep` and had internal test evidence only. The adapted markdown runs were therefore credited for search semantics, not indexed RedisSearch CLI performance. Raw: `results/reproduction/2026-07-01-official-workloads/redis-afs-md-indexed-search/summary.json` and `indexed-grep-tests.log`.

The earlier [June 14 W4 content review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-14-w4-cache-content-oracle-review.md) found two blockers in the initial evidence: the runner hashed the cache manifests but did not read their TSV, and populate_policy_map skipped cache_locality while literal fallbacks supplied the result. The repair read/materialized TSV entries and used map-first state dispatch with populated cache_rules. Raw: `results/phase1/20260614T-w4-cache-content-map/w4-cache-content.jsonl`, with four expected-content matches and zero failures. This establishes the repaired modified-kernel functional fixture, not actual ccache/BuildKit execution or stock admission of compiled Linux. Hashing a file that the executed code ignores cannot establish consumption of that input.

## Root cause

The required CLI adaptation selected a different backend with the same user-facing operation. This is directly established by the report’s dispatch-source inspection.

## Options and trade-offs

Following actual dispatch and observing backend activity costs diagnostic effort but supports the mechanism claim. Internal helper tests are useful bounded evidence, with less integration coverage. Keeping only the semantic output claim requires no extra mechanism experiment. Assuming feature use from server presence is cheap but invalid. The same distinction matters for Linux source bodies and stock admission; these external timings establish no current product speed.

## Decision and rule location

The historical report kept semantic reproduction and indexed helper tests separate and withheld indexed CLI performance. [AGENTS.md Execution evidence](../../AGENTS.md) and [design Measurement](../design.md) own actual executed subjects.

## Notice it early

Trace the command to its implementation and identify an observation that shows the claimed mechanism ran. Report output correctness separately from dispatch engagement and latency.
