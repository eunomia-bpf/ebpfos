# The ordinary-memory benefit returns after a live pool shrinks

One custom C client of real libsodium retains its first buffer while its
pool grows 1→8→32→64 and shrinks 8→1, for default-locked and explicit-unlock
modes. All surviving buffers retain their data and shadow state across stages;
first addresses and checksums are recorded. Each stage rotates 16,384 updates,
each with two protection changes and 32 data/shadow word updates. Allocation,
free, fork/COW and access probes are outside those loop timers. The existing
agent proposal in ordinary `mm/vma.c:is_mergeable_anon_vma` has no extension
hook; all other 338 source/authority pairs are unchanged across versions.

Two ordinary native/unchanged-copy/policy triples reverse guest order and
original/revised slot order. Explicit-unlock fixed samples are:

| Stage | Original ns/update, runs 0 / 1 | Revised ns/update, runs 0 / 1 | Revised/original, runs 0 / 1 | Same-copy second/first, runs 0 / 1 |
|---|---:|---:|---:|---:|
| grow 1 | 2,938.618 / 2,818.622 | 978.009 / 934.298 | 0.3328 / 0.3315 | 0.8884 / 0.8798 |
| grow 8 | 1,202.106 / 1,221.846 | 950.684 / 915.153 | 0.7908 / 0.7490 | 0.9902 / 0.9981 |
| grow 32 | 1,095.963 / 1,458.302 | 1,103.679 / 1,048.379 | 1.0070 / 0.7189 | 1.0033 / 1.0301 |
| grow 64 | 1,141.353 / 1,235.472 | 1,066.911 / 1,021.294 | 0.9348 / 0.8266 | 0.9927 / 1.0217 |
| shrink 8 | 1,211.363 / 1,162.678 | 970.953 / 915.673 | 0.8015 / 0.7876 | 0.9860 / 1.0942 |
| shrink 1 | 2,569.722 / 2,708.209 | 971.750 / 916.613 | 0.3782 / 0.3385 | 1.0071 / 1.0833 |

Observed one-buffer cost falls 62.2–66.9% across the initial/returned stages;
eight-buffer cost falls 19.8–25.1%. These are two ordinary pairs, one fixed
sample/body/stage/boot, not confidence intervals. Repeated post-refusal work
is not independent performance replication. Unchanged-copy ratios across all
cases span 0.880–1.481; none is subtracted. A 1.4806x locked shrink-to-one copy
ratio has zero target hits. Native unlocked final-one medians also vary
2,727.218→4,115.753 ns/update between ordinary boots; all samples remain.
[All cases and controls](resize-benefit.csv).

Separate counters confirm revised false returns at sizes 1/8 before and after
growth, and true returns with map_count≥128 at 32/64. High-pool ratios still
span 0.719–1.007: no merge-deferral benefit is credited there. Locked ratios span
0.955–1.112 with zero target calls; they likewise receive no policy-benefit
credit. [Actual returns/guards](../coverage/resize-cases.csv).

Unlocked native/original warm VMAs are 31/59/155/283 for sizes 1/8/32/64;
revised values are 33/61/155/283. The two extra VMAs at small sizes return after
shrinking; higher-count phases have the same totals as the original.
[All history/resource samples](resize-cases.csv),
[release checks](resize-cleanup.csv). No generic application speedup, compiler
price, automatic agent retuning, or security equivalence to locked memory is
claimed. Larger-pool regressions and [ENOMEM persisting after code rollback](cohort-state-analysis.md)
remain. Primary body comparisons use fresh commands; only the concurrent
command intersects live switches on its retained buffers.

Raw: `results/ev-eval-20261017-41/`. [Runner](../resize_run.py),
[reader](../resize_report.py), [C client](../usefulness/sodium_resize.c),
[counter](../coverage/resize_hits.bpf.c).
Linux 7.1.8 build 6, four vCPUs/2 GiB, retained context8459 image SHA256
`9fee8d4a292ca8470fcab2b457ee99ba1284dcf529291308cddbedd06c4e8b8d`.
Actual clock readbacks stay TSC; no separate cross-CPU clock proof.
EV39's 339-entry controller/manager, all source objects, write-authority tables,
entry locations and faulty body are unchanged. The original/revised memory
bodies came from the earlier complete-C translation-unit build, emitted BPF v4;
no policy or IR rewrite occurs here. The controller was built by Clang/LLVM
18.1.3; the new client uses GCC 13.3.0 and the counter Clang 18.1.3/BPF v3.
Unmodified libsodium 1.0.18-1ubuntu0.24.04.1 is reused; its prebuilt compiler
is unknown. Healthy logs use stock level 1, negative controls level 2.
The inherited 2,048-subprogram ceiling differs from upstream 256; this run
changes no verifier semantics/budget, product runtime, kernel, JIT or authority.
Other Linux code remains native under the declared boundary. No scheduler
policy or whole-image batch. No build or guest failure precedes these eight boots.
