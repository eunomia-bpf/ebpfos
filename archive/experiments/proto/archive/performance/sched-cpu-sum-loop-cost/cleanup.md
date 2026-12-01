# Finished raw retirement

Removed `results/proto-sched-cpu-sum-loop-cost-20261015-01/` after analysis, code, median/tail CSVs and the compiler handoff in `64ec16e617853104ff7d5ea0d7e79a10c9a27de0` were pushed and confirmed on `origin/main`. All eight KVM guests and host readers had finished; no open file descriptor referenced this run. It contained only this workstream's derived objects/image, diagnostic guest files, compressed outputs and reports.

Freed 790609920 allocated bytes (797027857 logical bytes). The eight-CPU child shared the same derived working inputs by symlink. No canonical IR, BTF, image, another workstream's result or active RT build was removed. Own `.build` trees remaining: zero. [Removal record](retirement.csv).
