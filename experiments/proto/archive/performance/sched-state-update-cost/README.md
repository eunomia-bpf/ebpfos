# Scheduler state updates and conditional quotient reuse

Question: how much do eight additional original scheduler bodies cost through
an already resolved direct call, and can the compiler avoid repeating the
deadline setter's division when its two divisors are equal?

Setup: retain RT's entire 135-body object, with real typed Linux globals and
842 writer declarations. Use separate native and compiled KVM runs, identical
native objects and arguments, one TSC clock, and patched direct calls. Sixteen
inputs per function exercise state updates and early returns. Complete object
bytes and return sums match native in every window. No scheduler entries are
published by this diagnostic.

| Function | Native ns | Compiled ns |
|---|---:|---:|
| `calc_load_fold_active` | 3.75 | 4.22 |
| `update_rq_avg_idle` | 5.00 | 5.16 |
| `sugov_iowait_boost` | 4.22 | 5.31 |
| `sugov_iowait_apply` | 4.53 | 5.47 |
| `__checkparam_dl` | 4.69 | 13.75 |
| `dl_param_changed` | 4.06 | 11.25 |
| `__setparam_dl` | 14.38 | 14.38 |
| `__setparam_fair` | 4.69 | 7.66 |

Values are medians across 16 input medians, each the median of three independent
loads' 32-call windows; this is not a workload-weighted average. Single-call
windows and all tails are retained in [latency.csv](latency.csv).

Result: conditional quotient reuse saves **4.06–5.00 ns** on equal-divisor
inputs in an alternating-form run inside one guest. Unequal divisors are
unchanged; zero/special-flag inputs lose about 0.31 ns. All three full objects
pass the ordinary verifier; the changed RT entry-context object also passes.
No check or budget changes. The transformation adds one equality test and
retains the original division on the other path.

What it teaches: compiler arithmetic selection can remove more time than its
small code-size change suggests. The largest remaining gaps in these eight
bodies coincide with protected record loads; spills, native calls and saved
loop state are absent here, so they cannot explain these gaps. This is not a
complete causal attribution of those guards.

Historical timing coverage grows **74 → 82 of RT's 135 bodies**; 53 remain
untimed. WK's newer completed table is **168 admitted**, not the earlier 208:
six of these eight remain admitted there, while both governor functions have
newer transport refusals. Their retained-object costs remain diagnostics, not
new admission claims. RT's 87-entry publication and six observed functions are
separate execution evidence.

[Analysis](analysis.md), [compiler and runtime handoff](handoff.md),
[comparison](comparison.csv), [paired differences](paired-savings.csv),
[scope](coverage.csv). Raw: `results/proto-sched-state-update-cost-20261015-01/`.
