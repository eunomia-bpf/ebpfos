# Fork: ten alternating Native and compiled pairs

Workload: one empty subshell fork+exit+wait per iteration, 300,000 iterations
per run. Each run boots one image; a pair runs Native then compiled, the next
pair runs compiled then Native, and every QEMU process is pinned to CPUs 0–3 so
neither arm migrates. Ten pairs, 20 boots, one job
(`experiments/perf/attribution/pairs.py --pairs 10`). Raw:
`TREE/raw/attribution/fork-pairs-20261112/`.

## Result

| | per fork |
|---|---:|
| Native, median of 10 | **80.30 µs** |
| compiled, median of 10 | **92.34 µs** |
| ratio, median | **1.159x** |
| ratio, mean ± s.d. | 1.140 ± 0.106 |
| ratio, range | 0.852 – 1.234 |

Per pair:

| pair | order | Native µs | compiled µs | ratio |
|---|---|---:|---:|---:|
| 0 | native–aot | 79.87 | 90.77 | 1.136 |
| 1 | aot–native | 79.97 | 91.23 | 1.141 |
| 2 | native–aot | 80.77 | 98.03 | 1.214 |
| 3 | aot–native | 80.47 | 99.30 | 1.234 |
| 4 | native–aot | 81.17 | 94.57 | 1.165 |
| 5 | aot–native | 80.67 | 92.50 | 1.147 |
| 6 | native–aot | 80.13 | 95.47 | 1.191 |
| 7 | aot–native | 79.30 | 92.17 | 1.162 |
| 8 | native–aot | 79.80 | 92.17 | 1.155 |
| 9 | aot–native | 104.70 | 89.20 | 0.852 |

## What the range means

Pairs 0–8 are a stable population: Native 79.3–81.2 µs (a 2.4 % spread),
compiled 90.8–99.3 µs, ratio 1.136–1.234. Pair 9 is different in **both**
arms — Native 104.70 µs and compiled 89.20 µs, the only pair where compiled
was faster. Its runs took 31.41 s and 26.76 s of wall time against 8–25 s in
the other pairs, so the host changed state during it (the container was also
running the composition boot and a census job). Pair 9 is reported, not
removed: it is the pair that establishes the range, and the median is what the
claim uses.

Median 1.159x is consistent with the single pair measured earlier (1.203x on a
quieter host) and with the pair-to-pair spread: **the compiled image costs
about 12 µs more per fork, 15–16 %**.

## Limit

The two arms run in separate boots, so the comparison carries host state
between boots as well as within a pair; alternating the order shares that
burden between the arms but does not remove it. The stated range is the
observed one over ten pairs, and a claim of a tighter interval needs more
pairs on an otherwise idle host, which is a longer job and not a different
method.