# Results index

One row per directory under `experiments/` and per finished schedule item in [implementation.md](implementation.md). The one-sentence column is taken from that item's `analysis.md` (or `README.md`); items with neither say **no analysis**. Milestones are from [paper-milestones.md](paper-milestones.md). Built incrementally by the INDEX lane.

| item | what it established | status | evidence path | milestone | usable in paper |
|---|---|---|---|---|---|
| a-asm | no analysis | retired (archived as a stopped experiment) | experiments/a-asm/STATUS.md | none | no — no analysis.md |
| A1 | The shared x86 JIT emits ELF relocations and native patch-site tables so a focused image with 366 original bodies (7 verified, 359 trusted) links and passes 21 matched native/AOT KVM comparisons. | current (historical pilot; current inputs come from IMAGE) | experiments/aot/a1/analysis.md | M1 evidence, M1 not met | no — pilot counts, not the six numbers |
| A2 | The AOT image boots in KVM and matches native Linux, installing 2,561 of the offered bodies in an image of 148 verified, 2,460 trusted and 20,601 native definitions. | current (historical pilot; current coverage only from MEASURE) | experiments/aot/a2/analysis.md | M1 evidence, M1 not met | no — image counts, not the six numbers |
| A3c | The init pilot boots with 68 verified, 1,066 trusted and 22,239 native definitions, replaces 962 of 1,748 init definitions and frees init memory normally. | superseded by A3d (broader integration continues there) | experiments/aot/a3c/analysis.md | M1 evidence, M1 not met | no — superseded pilot |
| allbpf-20261028 | no analysis | current (frozen input/record set, no report) | experiments/allbpf-20261028/results.csv | none | no — no analysis.md |
| aot | no analysis (parent directory of A1, A2, A3, A3b, A3c, A3d, AOTDEMO, LIVEAOT) | current (container, not a result) | experiments/aot/ | none | no — container directory |
| AOTDEMO | Two containers over one shared lower file run different versions of a real AOT component and switch and roll back independently while their workloads continue, in KVM. | current | experiments/aot/aotdemo/analysis.md | M4 (mechanism shown; counts open) | yes — mechanism claim, counts open |
| arena-atomic-rmw | no analysis; the README records only that the fixture is retired and its results archived. | retired | toolchain-before-end-state/arena-compat-probes/arena-atomic-rmw.md | none | no — retired fixture |
| arena-cross-program | no analysis; the README records only that the fixture is retired and its results archived. | retired | toolchain-before-end-state/arena-compat-probes/arena-cross-program.md | none | no — retired fixture |
| arena-fault-semantics | no analysis; the README records only that the fixture is retired and its results archived. | retired | toolchain-before-end-state/arena-compat-probes/arena-fault-semantics.md | none | no — retired fixture |
| arena-reserved-page | no analysis; the README records only that the fixture is retired and its results archived. | retired | toolchain-before-end-state/arena-compat-probes/arena-reserved-page.md | none | no — retired fixture |
| asmjit | no analysis | current (c6 sub-experiment) | experiments/asmjit/c6 | none | no — no analysis.md |
| audit | no analysis | current (review/audit records) | experiments/audit/ | none | no — no analysis.md |
| bisect | no analysis (ladder notes only) | current (rung-2 fault bisection in progress) | experiments/bisect/ladder-20261102.md | none | no — no analysis.md |
| C1 | The production compiler lowers per-CPU access through an existing KOperation or `bpf_this_cpu_ptr` and keeps unlowerable bodies native whole, passing 512 KVM comparisons over four CPUs with 1,790 of 1,901 functions compiled in the whole-class comparison. | current | experiments/p-compiler/c1/analysis.md | none | no — focused programs, no whole-image count |
