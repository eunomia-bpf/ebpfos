# Completed cost-output retirement

After source, analysis and every small extract were pushed in `17d2c60b2`,
removed only the two owned `results/proto-sched-percpu-check-cost-20261016-01/`
and `-02/` trees:2,197 regular files,100,737,928 logical bytes/105,648,128
allocated bytes. Descriptor, mapping, working-directory and argument scans
found0 active readers;0 external hardlinks. Two kernel-source symlinks were
removed without following them. No canonical or borrowed IR/BTF/image/build
was removed, and this work created0 own `.build` trees. [Per-tree extract](retirement.csv).

Source, all timing samples, loaded machine-code rows and controls remain in
Git. This removes completed raw logs, JIT/BPF byte dumps, source snapshots and
build inputs; replay requires regeneration from the recorded frozen WK
inputs. Retirement makes no additional execution or performance claim.
