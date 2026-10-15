# Scheduler CPU sums and repeated scalar calculations

Question: what do three previously untimed scheduler CPU-sum loops cost,
and can sharing their repeated bit-index calculation remove the extra work?

Setup: RT's complete 106-original linked scheduler object, real Linux
per-CPU runqueues, fixed direct bindings, separate native/compiled KVM guests
and TSC timing. Four and eight configured CPUs, CPU0 online. The compiler
changes LLVM IR in C++; normal verification and its limits remain unchanged.
All four selected functions remain admitted in WK's completed `194939Z` table.

Median ns/call from 32-call windows, four configured CPUs:

| Function | Native | Original compiled | Share calculation | Then inline |
| --- | ---: | ---: | ---: | ---: |
| `nr_running` | 5.47 | 15.63 | 12.19 | 11.56 |
| `nr_iowait` | 9.38 | 46.09 | 34.06 | 31.25 |
| `nr_context_switches` | 9.38 | 46.88 | 32.81 | 29.69 |
| `nr_iowait_cpu` | 2.81 | 5.94 | unchanged code | unchanged code |

Result: eight KVM guests, **30 complete-object admissions**, **251,544
matching windows / 2,823,180 timed calls**. Sharing removes one repeated
calculation/call per iteration and all three loops' eight-byte spill slots.
Paired savings across inputs/copies are 10.9–14.7 ns for four-CPU sums;
inlining saves a further 2.2–5.0 ns. Eight-CPU sums improve from 87–88 ns to
54–57 ns, versus 15.9 ns native. Every per-CPU lookup and NULL check remains.

What it teaches: duplicate outlined arithmetic increases both calls and
register pressure. Sharing before inlining gives the larger saving here.
Inlining expands JIT text and verifier work while producing a smaller extra
saving. Native code uses one bit-scan instruction and direct per-CPU address
calculation; that remaining difference is not fixed by removing a spill.

[Short analysis](analysis.md), [U/V/P/RT handoff](handoff.md),
[median/tails](comparison.csv), [paired gains](paired-gains.csv),
[eight-CPU controls](eight-cpu-summary.csv), [whole-object census](ir.csv),
[scope](coverage.csv). Historical current-object coverage is 82/106;
24 have never been timed, 102 are not retimed here. Whole-set timing ranking
remains incomplete. This experiment activates zero real Linux entries.

Raw: `results/proto-sched-cpu-sum-loop-cost-20261015-01/`.
Run `run.py --out <fresh-path> --stage build`, `image.py --out <path>`, then
stages `variants`, `controls`, `native`, `compiled`, `fused`, `inline`,
`paired`, `context`; run `report.py`, `audit.py` with the same `--out`.
For the eight-CPU control, create `<path>/domain-eight/work` as a symlink to
`../work`, copy only the small `measurement-image.json.gz` into that child,
and run `native` and `paired` there with `--cpus 8`. Finish with
`complete.py --out <path>`. Reproduction of these exact objects requires the
retained RT inputs identified in [artifacts.csv](artifacts.csv).

The completed raw run was deleted after publication under the shared-disk
cleanup instruction. [Removal record](cleanup.md), [pushed citation](retirement.csv).
