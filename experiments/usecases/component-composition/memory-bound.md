# Bounding the packaging jobs by memory (2026-11-12)

The phobos-vt container was OOM-killed at 10:49 and 11:10 UTC (restart 7).
`census-unit` processes hold about 4.3 GiB each; two arms were being packaged
in parallel beside another lane's units step, and the job list came from a
parent `make -j24`.

## What was actually unbounded

`tools/aot/units.mk` already sizes its own parallelism from memory
(`override MAKEFLAGS += -j$(UNIT_JOBS)`, `tools/common.memory_jobs`, 4,608 MiB
per unit and 12,288 MiB reserve). The unbounded path was
`runtime/link/source_proposal.py`: it ran `make` on the whole unit list with no
`-j`, so it inherited `MAKEFLAGS` from the parent and used that job count.
Fixed: it asks `memory_jobs` itself and passes an explicit `-j`, which GNU make
lets override an inherited value.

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
