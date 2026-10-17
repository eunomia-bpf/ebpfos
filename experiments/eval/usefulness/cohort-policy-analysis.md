# The ordinary-memory benefit survives with 339 functions linked

The existing agent change to `mm/vma.c:is_mergeable_anon_vma` is verified and
switched in place with the other 338 RT functions. It changes ordinary memory
code with no extension hook. The source defers populated shared-anonymous-VMA
merges only for one mm user, map_count<128 and more than 16 free mapping slots.
Both policy versions came from the earlier complete-C translation-unit build.
The other 338 objects and authority tables are byte-identical across versions;
every version still uses independently loaded code copies.
[Input differences](../coverage/cohort-policy-version-inputs.csv),
[relocation](cohort-policy-relocation.csv).

Two ordinary native/unchanged-copy/policy triples reverse guest order and the
original/revised slot order. Primary results use one fixed measured sample per
case/version/boot; repeated post-refusal work is not pooled as independent
performance replication. Explicit-unlock batch costs are:

| Workers | Original ns per aggregate update | Revised ns per aggregate update | Revised/original | Unchanged second/first |
|---|---|---|---|---|
| 1 | 2,708.603 / 2,512.134 | 1,020.744 / 1,041.538 | 0.3769 / 0.4146 | 0.9609 / 1.0338 |
| 4 | 3,906.578 / 4,579.323 | 276.177 / 283.036 | 0.07070 / 0.06181 | 1.1301 / 1.1504 |

Thus observed cost falls 58.5–62.3% with one worker and 92.9–93.8% per aggregate
update with four. Four-worker values are inverse aggregate throughput, not
single-operation latency. The timed loop includes periodic COW checks.
The complete mixed locked/unlocked client command, including startup,
validation and cleanup, costs 0.228–0.239x the original command in the same
policy boots. [All case ratios and controls](cohort-policy-ratios.csv),
[raw cases](cohort-policy-cases.csv), [whole commands](../overhead/cohort-policy-workloads.csv).
These are two ordinary pairs with shared-host/history/code-placement variation,
not confidence intervals or a general application/OS speedup. Unchanged-copy
four-worker controls themselves slow 13.0–15.0%; no correction is subtracted.

Default-locked cases retain 4 KiB per worker and have zero selected-entry calls.
Locked policy ratios range 0.950–1.082 with four workers; unchanged-copy ratio
0.7283 still appears. No memory-policy benefit is credited to those zero-hit
cases. Native one-worker locked cost also varies 2,467.837→978.502 ns/update
between ordinary boots. All timings stay visible.

Unlocked native/original workers retain 31 process VMAs after warm-up and
measurement, revised 33; all finish with 29 and zero user pages remaining.
All 690 allocations are freed, 14,490 COW checks and 4,140 access probes pass.
The two extra VMAs per buffer are a resource tradeoff. Larger-pool regressions,
locked/fork/shared-mm negatives and the earlier ENOMEM persisting after code
rollback remain; this run's recovery clients allocate fresh buffers.
[Worker state](cohort-policy-workers.csv),
[earlier retained-state counterexample](catalog-state-analysis.md).

Raw: `results/ev-eval-20261017-39/`. [Runner](../cohort_policy_run.py),
[reader](../cohort_policy_report.py), [C++ evaluation control](../cohort_policy_control.cpp).
Linux 7.1.8 build 6, four vCPUs/2 GiB, context8459 boot SHA256
`9fee8d4a292ca8470fcab2b457ee99ba1284dcf529291308cddbedd06c4e8b8d`;
actual before/after TSC readbacks, no separate cross-CPU clock proof.
Clang/LLVM 18.1.3, BPF v4 bodies/BPF v3 manager/counter; GCC 13.3.0 C client.
Libsodium 1.0.18-1ubuntu0.24.04.1 is unchanged; its prebuilt compiler is unknown.
The C++ image/field tools report zero descriptor/GEP/materialized-instruction
changes; all three newly emitted objects/field tables equal EV35's bytes.
Native entry sites are freshly prepared for this ELF. The existing full-C
proposal is reused, not newly compiled or inserted into IR here.
Healthy loads use the unchanged RT loading primitive at stock log level 1;
actual negative-control logs stay at default level 2. No proof budget changes.
The inherited 2,048-subprogram ceiling differs from upstream 256; the million
instruction budget and verifier semantics are unchanged. Other Linux code
stays native under the declared boundary. No kernel/product-runtime/verifier/
JIT/authority or source-policy change; no scheduler policy or whole-image batch.
