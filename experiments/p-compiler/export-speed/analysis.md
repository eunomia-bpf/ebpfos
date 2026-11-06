# Parallel export qualification

The question is whether A can load distinct real rung1 functions concurrently
without changing the objects, per-function verdicts or result receipts.

The 128 inputs come from task3's retained batch000, using its native image,
configuration and retained engine, and the same newly built exporter binary
for both arms. This is a diagnostic cohort, not the selected six-rung campaign.
The guest had 1 GiB RAM and four vCPUs. Serial used one loader; the parallel arm
used two forked workers. Both used the production loader and JIT exporter.
No verifier rule, budget or acceptance check changed.

| Arm | Seconds | Peak job RSS bytes | Guest count |
| --- | ---: | ---: | ---: |
| Serial | 213.715 | 1027932160 | 1 |
| Two load workers | 120.013 | 1255485440 | 1 |

All final object bytes, function records, manifests and receipt result fields
match. Commands truthfully differ by the load-worker option. Only the kernel's
nondeterministic verification-time line is normalized in rejection text; raw
logs remain retained. Worker timestamps demonstrate two overlapping object
admissions in the same guest. Wall time improves 1.78 times for this sample.

Job49 completed both guest arms, but comparison initially stopped at Python's
131072-byte CSV field limit. The production collector already lifts that
library limit. The diagnostic now does the same, and light job57 completed
comparison on the unchanged guest artifacts with zero differences.

The existing cross-guest probe also compared 32 real inputs with zero result
differences: serial 27.202 s versus two guests 19.148 s. Its raw report is
/workspaces/store/export-speed-rung1-probe-v2/comparison.json.

The census entry point now defaults to available-memory guest concurrency and
two load workers per guest. --jobs 1 --load-jobs 1 restores serial execution.
The lower-level exporter remains serial by default for retained-driver replay.
The comparison explicitly selects one loader for its serial arm.

This does not prove a full-rung time or qualify the new campaign kernel.
The retained full-batch replay stopped on independent missing native bindings,
and REPRO has separately observed verifier-state OOM. Those failures are not
hidden by the loader pool. Current acceptance remains with REPRO and TEST.
