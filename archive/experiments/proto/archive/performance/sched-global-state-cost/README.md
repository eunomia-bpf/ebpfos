# Scheduler global state and direct body costs

Question: what do six untimed global-state functions cost, and do repeated
NULL-check cleanup or a divisor-one branch remove their largest visible costs?

Setup: separate native/compiled KVM guests, fixed direct calls, identical
initialized real Linux objects and TSC timing. First compare compiler forms
in the retained106-original object; then measure RT's exact published
119-original object, whose116 entries activate together. All six selected
functions remain admitted in WK's completed `205136Z` table (234 own bodies). No private map
replaces a global or per-CPU object. Normal verifier checks/limits remain.

Median ns/call,32-call windows, **RT's published119-original object**:

| Function | Native | Compiled |
| --- | ---: | ---: |
| `effective_cpu_util` | 4.84 | 12.50 |
| `idle_cpu` | 3.28 | 8.44 |
| `dl_bw_visited` | 3.44 | 8.75 |
| `cpu_idle_poll_ctrl` | 3.13 | 5.16 |
| `sched_update_scaling` | 8.28 | 9.69 |
| `update_max_interval` | 3.13 | 5.63 |

Result: **nine KVM guests /54 complete-object admissions**, **324,648 matching
windows /11,045,700 recorded timed calls**. One controller failed after loading
but before recording timings. Exact returns, all affected globals, the complete
seeded runqueue and output buffers match native. Three copies/form; a longer
control uses five copies and256 calls/window.

Ordinary branch reasoning removes one IR NULL check, but retains the same
609-byte JIT size, eight address guards and eight-byte spill. Its speed
ranking changes between copies: **no reliable gain**. A divisor-one branch
adds five JIT bytes and saves **1.2–2.1ns** across copies for the large-value,
non-logarithmic scaling cases. Small-value cases are mostly neutral; other
CPU counts/divisors are unmeasured. This is not a universal optimization policy.

What it teaches: count physical code and compare resident copies before
pricing an IR check. The remaining gap combines guarded record accesses,
per-CPU address lookup and code generation. Native source calls and external
saved loop state are absent in these six bodies; neither explains their gaps.

[Short analysis](analysis.md), [U/V/P/RT handoff](handoff.md),
[current119 medians/tails](current-119-comparison.csv),
[long paired gains](long-summary.csv), [whole119 census](current-119-ir.csv),
[spill frames](current-119-frames.csv), [coverage](current-119-coverage.csv).
Historical current-object coverage is98/119;21 lack controlled body timings, including three
always-trapping functions with no returning-call cost. Whole-set timing ranking
remains incomplete. This experiment adds zero live entries; RT's116-entry
publication/BusyBox/rollback evidence remains [separate](../../../../../../experiments/rt-live/entry-types-analysis.md).

Raw: `results/proto-sched-global-state-cost-20261015-01/`, including
`long-window/` and `current-119/`. [Reproduction and retired-input limits](reproduce.md).

Completed raw output was deleted after the analysis and CSVs were pushed,
under the shared-disk instruction. [Removal record](cleanup.md).
