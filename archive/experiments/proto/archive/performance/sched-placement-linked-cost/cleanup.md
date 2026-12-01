# Finished output retirement

After measurement commit `7b9f86a80c25c1caed6b97414927efa88fa010d3` was pushed and verified
on `origin/main`, removed `results/proto-sched-placement-linked-cost-20261015-01/`: **800514048 allocated bytes**, 807924995 logical bytes, 353 regular files.

The committed analysis cites the entire result directory, including host
failures. Every source/CSV/analysis matched the pushed commit before removal.
A process command/cwd/open-file scan found zero active readers. Only this
owned result tree was removed; canonical IR, BTF, images and other workstreams’
results/builds were untouched. Owned `.build` trees remaining: **0**.

The README, short analysis, exact C++ transformations, native/source audits,
all timing summaries and per-copy tails remain committed. Reproduction now
requires the matching retained/rebuilt RT component and P native image as
listed in reproduce.md; historical result paths denote retired evidence.
