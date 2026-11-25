# Item 26 quiet table: nginx (job 1626, complete)

Coordinator ran the item 26 chain from 2026-11-25 04:21 UTC, holding
`quiet.lock` throughout. This file records the first of its four commands.
Job 1626 finished `Success` at 04:42:45 UTC after ten stock → Native → AoT
cycles, thirty arms.

## Result

Ratios are the runner's own `summary.json`, medians of ten paired values:

| metric | ratio | median | min | max |
|---|---|---|---|---|
| nginx.requests (req/s, higher is better) | Native/stock | 0.7819 | 0.7426 | 0.7895 |
| | AoT/stock | 0.6270 | 0.5924 | 0.6376 |
| | AoT/Native | 0.8064 | 0.7626 | 0.8329 |
| nginx.p99 (ms, lower is better) | Native/stock | 1.1405 | 0.8465 | 1.4234 |
| | AoT/stock | 1.2698 | 1.0560 | 5.5030 |
| | AoT/Native | 1.1028 | 1.0048 | 4.6384 |

Every arm's connect/read/write/timeout/HTTP error counters are zero, so
`request_error_pairs` is 0 for both metrics.

Reading it as the metric units require: stock serves about 28 % more requests
per second than Native (0.7819) and about 59 % more than AoT (0.6270); Native
serves about 24 % more than AoT (0.8064). Latency runs the other way, Native
p99 14 % above stock and AoT 27 % above stock.

## Host covariates, per arm per cycle

`triples.py` joins each arm to the `contention.json` that arm wrote.

| cycle | stock load/wait ms | native | aot | hint |
|---|---|---|---|---|
| 0 | 4.01 / 2540 | 4.09 / 2422 | **8.81 / 8667** | one arm above twice another |
| 1 | 7.83 / 2560 | 6.38 / 2548 | 5.93 / 2568 | |
| 2 | 4.88 / 2449 | 5.08 / 2566 | 4.95 / 2549 | |
| 3 | 4.29 / 2564 | 4.27 / 2527 | 4.25 / 2580 | |
| 4 | 4.40 / 2582 | 6.01 / 2574 | 7.66 / 2563 | |
| 5 | 5.78 / 2574 | 5.01 / 2431 | 4.71 / 2542 | |
| 6 | 4.51 / 2596 | 4.77 / 2646 | 5.32 / 2685 | |
| 7 | 4.92 / 2420 | 4.78 / 2505 | 4.79 / 2604 | |
| 8 | 4.39 / 2509 | 4.21 / 2588 | 4.21 / 2566 | |
| 9 | 4.03 / 2488 | 4.13 / 2501 | 4.25 / 2649 | |

Across 30 arms, load1 spans 4.01–8.81 and cumulative vCPU wait 2,420–8,667 ms.
Only cycle 0's AoT arm is out of line; every other cycle has all three arms
within a narrow band.

Cycle 0's effect, retained rather than dropped:

| metric | median, all ten | median, cycle 0 excluded |
|---|---|---|
| requests Native/stock | 0.7819 | 0.7803 |
| requests AoT/stock | 0.6270 | 0.6275 |
| requests AoT/Native | 0.8064 | 0.8066 |
| p99 Native/stock | 1.1405 | 1.1374 |
| p99 AoT/stock | 1.2698 | 1.2692 |
| p99 AoT/Native | 1.1028 | 1.0948 |

The throughput ratios move by less than 0.001; only the p99 maxima reflect it.

## What this measures

All three arms run the same payload off the same data disk at 2 GiB and four
vCPUs pinned to host CPUs 0–3, 5 s warmup and a 30 s `wrk` window. The
kernels identify themselves: stock `7.1.8-070108-generic`, Native and AoT
`7.1.8+`. No component is published (`program-counts.jsonl` lists no
registered program), so this is each kernel's own nginx cost.

## Against the published nginx row

The paper's `RealNginxCost` 1.142 and `RealNginxTail` 0.877 come from job
1950: ten Native/AoT pairs on a shared host peak load 6.69–10.09, no stock
arm. Here:

| | 1950 (shared host) | this cohort |
|---|---|---|
| Native/AoT throughput | 1.142 | 1.2401 = 1/0.8064 |
| AoT/Native p99 | 0.877 | 1.1028 |

So on a quieter host with a stock arm interleaved, the throughput cost is
about 9 % larger and the p99 sign reverses. Both are medians of paired ratios,
so this is a candidate host-and-neighbour effect; the paper's row is untouched
and this cohort is the record that would justify changing it.

## Limits

- One of four table commands; PostgreSQL, Redis and the libbpf compilation
  follow in jobs 1627–1629.
- The stock kernel is a different build with different timer, scheduler,
  cgroup, mitigation and paravirtual settings; see the configuration table in
  [analysis.md](analysis.md). No ratio here is an isolated compiler cost.
- Cycle 0's AoT arm is contaminated by host load; it is kept, and its effect
  is shown above rather than removed.