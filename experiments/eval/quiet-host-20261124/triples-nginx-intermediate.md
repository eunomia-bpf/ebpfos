# Item 26 quiet table: first readings

Coordinator started the item 26 chain 2026-11-25 04:21 UTC (jobs 1626 nginx →
1627 PostgreSQL → 1628 Redis → 1629 libbpf), lane `COORDINATOR-ITEM26`, holding
`quiet.lock` throughout. VERIFY submits no guest and runs no CPU-heavy host work
while it is held; this file records readings from the retained raw output.

## nginx, first six of ten cycles (intermediate, not the final cohort)

Ten pairs planned; six completed when this was read (04:36 UTC). Ratios are
the runner's own, from `summary.json` and `pairs.csv`, and they move as later
cycles land:

| metric | ratio | median | min | max |
|---|---|---|---|---|
| nginx.requests (req/s, higher better) | native/stock | 0.7789 | 0.7426 | 0.7895 |
| | aot/stock | 0.6249 | 0.5924 | 0.6376 |
| | aot/native | 0.8020 | 0.7626 | 0.8137 |
| nginx.p99 (ms, lower better) | native/stock | 1.1729 | 0.8465 | 1.4234 |
| | aot/stock | 1.3337 | 1.0560 | 5.5030 |
| | aot/native | 1.0854 | 1.0048 | 4.6384 |

Request error counters are zero in every arm of every cycle read here.

## Host covariates, per arm per cycle

`triples.py` joins each arm with the `contention.json` the runner wrote for
that same arm. Peak load1 and cumulative vCPU runqueue wait:

| cycle | stock | native | aot | hint |
|---|---|---|---|---|
| 0 | load 4.01 / wait 2540 ms | 4.09 / 2422 | **8.81 / 8667** | one arm above twice another |
| 1 | 7.83 / 2560 | 6.38 / 2548 | 5.93 / 2568 | ok |
| 2 | 4.88 / 2449 | 5.08 / 2566 | 4.95 / 2549 | ok |
| 3 | 4.29 / 2564 | 4.27 / 2527 | 4.25 / 2580 | ok |
| 4 | 4.40 / 2582 | 6.01 / 2574 | 7.66 / 2563 | ok |
| 5 | 5.78 / 2574 | 5.01 / 2431 | 4.71 / 2542 | ok |

Cycle 0's AOT arm ran at more than twice the load of its siblings, with 8.7 s
of vCPU wait against about 2.5 s, so its p99 of 18.6 ms is contaminated. Its
effect is confined to the latency tail:

| metric | median, all six | median, cycle 0 excluded |
|---|---|---|
| nginx.requests native/stock | 0.7789 | 0.7742 |
| nginx.requests aot/stock | 0.6249 | 0.6257 |
| nginx.requests aot/native | 0.8020 | 0.8063 |
| nginx.p99 native/stock | 1.1729 | 1.1593 |
| nginx.p99 aot/stock | 1.3337 | 1.2692 |
| nginx.p99 aot/native | 1.0854 | 1.0759 |

So the throughput ratios are not driven by the contaminated arm; the p99
maxima are.

## What these numbers are

All three arms are the same payload on the same data disk at 2 GiB and four
vCPUs with CPUs 0–3 pinned, 5 s warmup and a 30 s wrk window. The images are
distinct and self-identifying: stock reports `7.1.8-070108-generic`, Native
and AoT report `7.1.8+`. No component is published in these arms
(`program-counts.jsonl` lists no registered programs), so this compares the
three kernels' own nginx cost, not a publication.

## Against the published nginx row

The paper's nginx row (`RealNginxCost` 1.142, `RealNginxTail` 0.877) comes from
job 1950: ten Native/AoT pairs on a shared host whose per-arm load1 peaked
6.69–10.09, no stock arm. This quiet cohort measures the same witness freshly
with a stock arm beside it:

| | 1950 (shared host) | these six cycles | these, cycle 0 excluded |
|---|---|---|---|
| Native/AoT throughput | 1.142 | 1.2469 | 1.2402 |
| AoT/Native p99 | 0.877 | 1.0854 | 1.0759 |

The throughput cost here is about 9 % larger and the sign of the p99 figure
reverses. Both are medians of paired ratios; the difference between them is a
candidate effect of a quieter host and of a stock arm in the cycle, and with
six of ten cycles it is not yet settled. The published row stands until the
full cohort is read.

## Limits

- Intermediate: six of ten cycles and only the first of the four table
  commands; later cycles move the medians. Nothing here is the item 26 result.
- The stock kernel is a different build (Ubuntu mainline, GCC, paravirtual
  guest support enabled, `HZ_PERIODIC` off) while ours is `HYPERVISOR_GUEST=n`
  with `HZ_PERIODIC=y`; see `experiments/eval/stock-linux-20261124/
  paravirt-config-differences.md`. These are configured-system differences,
  not an isolated compiler cost.
- Cycle 0's AOT arm is retained, not dropped. Every arm stays in the raw
  record; the table above only shows what it changes.