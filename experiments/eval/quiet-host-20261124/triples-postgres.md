# Item 26 quiet table: PostgreSQL (job 1627, complete)

Second of the four item 26 commands. Job 1627 ran ten stock → Native → AoT
cycles and returned `Success` at 05:05:32 UTC.

## Result

Medians of ten paired ratios, the runner's own `summary.json`:

| metric | ratio | median | min | max |
|---|---|---|---|---|
| postgres.transactions (txn/s, higher is better) | Native/stock | 0.5296 | 0.3839 | 0.5442 |
| | AoT/stock | 0.5025 | 0.3961 | 0.5091 |
| | AoT/Native | 0.9426 | 0.7597 | 1.0748 |
| postgres.latency (average ms, lower is better) | Native/stock | 1.8885 | 1.8375 | 2.6045 |
| | AoT/stock | 1.9900 | 1.9642 | 2.5246 |
| | AoT/Native | 1.0609 | 0.9304 | 1.3163 |
| postgres.p99 (ms, lower is better) | Native/stock | 1.7893 | 1.7399 | 3.0171 |
| | AoT/stock | 1.9486 | 1.8818 | 2.8657 |
| | AoT/Native | 1.0827 | 0.8990 | 1.5465 |

Zero request-error pairs for all three metrics.

In the metrics' own units: stock commits about 1.9× the transactions per
second of Native (0.5296) and about 2.0× of AoT (0.5025); Native and AoT are
within 6 % of each other (0.9426). Latency follows: Native's average is 1.89×
stock's and AoT's 1.99×; p99 1.79× and 1.95×.

## Host covariates

`triples.py` join, per arm (`postgres-hosts.csv`):

| cycle | stock load/wait ms | native | aot |
|---|---|---|---|
| 0 | 6.98 / 2593 | 6.59 / 2552 | 9.40 / **13524** |
| 1 | 8.94 / 2643 | 9.84 / **20752** | 9.08 / **16931** |
| 2 | 8.59 / 2598 | 6.04 / 2501 | 6.81 / **5047** |
| 3 | 6.17 / 2492 | 4.94 / 2446 | 4.29 / 2213 |
| 4 | 4.48 / 2604 | 8.48 / **7464** | 7.88 / 2438 |
| 5 | 5.72 / 2674 | 4.51 / 2137 | 4.16 / 2238 |
| 6 | 3.98 / 2408 | 3.88 / 2232 | 3.27 / 2231 |
| 7 | 3.44 / 2648 | 3.75 / 2286 | 4.37 / 2261 |
| 8 | 4.01 / 2565 | 3.93 / 2202 | 4.02 / 2379 |
| 9 | 4.20 / 2533 | 3.78 / 2232 | 4.03 / 2494 |

This cohort is less quiet than the nginx one: load1 spans 3.27–9.84 and one
arm accumulated 20,752 ms of vCPU wait against a 2,200–2,700 ms baseline.
Cycles 0, 1, 2 and 4 each contain an arm above 4 s of wait; 3 and 5–9 do not.
`triples.py`'s pairwise load test does not flag them because the junk is in
runqueue wait rather than in peak load, which is why the wait column is listed
here in full.

That contamination does **not** explain the gap. Restricting to the six cycles
whose three arms all stayed under 4 s:

| metric | all ten | six quiet cycles |
|---|---|---|
| transactions Native/stock | 0.5296 | 0.5325 |
| transactions AoT/stock | 0.5025 | 0.5049 |
| transactions AoT/Native | 0.9426 | 0.9426 |
| latency Native/stock | 1.8885 | 1.8781 |
| latency AoT/stock | 1.9900 | 1.9806 |
| p99 Native/stock | 1.7893 | 1.7816 |
| p99 AoT/stock | 1.9486 | 1.9065 |

Every figure moves by under 4 %, so the stock/our-kernel gap is a property of
the systems compared, not of the host minutes they happened to share.

## Reading it

All arms run the same pgbench workload off the same data disk at 2 GiB and four
vCPUs pinned to CPUs 0–3, with the same warmup and 30 s window; the kernels
report `7.1.8-070108-generic` (stock) and `7.1.8+` (ours); no component is
published. The configuration table in [analysis.md](analysis.md) lists what
differs: stock has mitigations on, cgroups, `CONFIG_NUMA`, scheduler
statistics and a distribution's timer machinery; ours is a minimal kernel with
`HYPERVISOR_GUEST=n`. PostgreSQL is the workload in this table most sensitive
to scheduling and memory decisions, and it is also where the two-family gap is
largest, so the ratio should be read together with that table rather than as a
compiler cost.

## Against the published PostgreSQL row

The paper's `RealPgCost` 1.058 and `RealPgTail` 1.016 come from job 1951:
ten Native/AoT pairs on a shared host, no stock arm.

| | 1951 (shared host) | this cohort |
|---|---|---|
| Native/AoT throughput | 1.058 | 1.0609 = 1/0.9426 |
| AoT/Native p99 | 1.016 | 1.0827 |

Throughput cost reproduces closely (1.058 against 1.0609, under 0.3 %); the
p99 cost is about 6.6 % larger here. That is a much smaller divergence than
nginx's, and it is recorded rather than applied: the published row stands.

One design difference is visible in both pair files and should be read with
the numbers: 1951 alternates its order (`native-aot` on even pairs,
`aot-native` on odd), while this cohort always runs `stock-native-aot` in that
order, because a stock arm was added in front. Within each arm order, 1951's
own spread is wide enough (per-pair throughput cost 0.885-1.233 in the same
file) that the 0.3 % agreement of the medians is a consistency check, not a
precision claim.

## Limits

- Second of four commands; Redis and the libbpf compilation follow.
- The host windows are not as quiet as nginx's; the six-cycle restriction above
  is the evidence that the ordering survives it.
- No ratio here isolates a compiler or verifier cost.