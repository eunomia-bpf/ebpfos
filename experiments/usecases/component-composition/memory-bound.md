# Bounding the packaging jobs by memory (2026-11-12)

The phobos-vt container was OOM-killed at 10:49 and 11:10 UTC (restart 7).
`census-unit` processes hold about 4.3 GiB each; two arms were being packaged
in parallel beside another lane's units step, and the job list came from a
parent `make -j24`.

## What was actually unbounded

Both make entries and the preparation pool needed a bound. The first
`units.mk` change assigned `MAKEFLAGS` inside the makefile, which did not shrink
the current make's command-line `-j24`: the real concurrency control in job 529
observed eight children against a two-worker budget. Commit `f0a28198fe` instead
delegates the requested goals once to a child make with an explicit bounded
`-j`. The same control then observed exactly two children even when the caller
supplied `-j24 JOBS=1000 UNIT_JOBS=1000`.

`runtime/link/source_proposal.py` also inherited the parent's parallelism.
It now passes an explicit memory-sized `-j`. Both it and `units.mk` use the
shared `tools.common.memory_workers`: 4,608 MiB per unit, 12,288 MiB reserved,
and a wait when even one unit would spend that reserve. `census.prepare`
independently bounds its worker pool, so a direct caller cannot bypass the
policy with a larger `jobs` argument. Job 530 passed all six focused controls
in 27.29 seconds, including the actual make concurrency and memory sampler.

## The bound, measured

| reading | available | census-unit processes |
|---|---:|---:|
| before this turn's work | 56 GB | — |
| both arms packaging in parallel | 19–21 GB | 6 |
| lowest during the parallel pair | **13 GB** | 6 |
| one arm only | 31 GB | 6 |

Two arms at once drove available memory to 13 GB, one gigabyte above the
reserve, so the second arm was stopped and the pair now runs one at a time.
`tools/common.memory_jobs` computes **9 workers** at 51 GB free, which is the
"about 10 at once" the coordinator asked for (61 GB total, 12 GB kept free,
4.5 GB per unit).

Jobs now also write `memory-after.txt` beside `memory.txt`, so an overrunning
run leaves evidence of how far it went; before this, only the pre-run reading
existed.

The shared tree wrapper additionally samples its whole process tree once per
second into `memory.csv` and appends completed summaries to `memory.jsonl`.
RSS sums count shared pages per process; these are sampled RSS peaks, not a
cgroup high-water mark. Available-memory samples include peer jobs. Job 530
was stopped before its preparation pool started: its 140 retained samples
show a 1.432 GiB owned-tree peak while host available memory fell to 6.365 GiB.
Its raw samples remain at
`/workspaces/store/trees/edit-loop-native/raw/steps-verified-memory-bound3-20261112/memory.csv`.
