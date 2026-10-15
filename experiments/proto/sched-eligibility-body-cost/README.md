# Scheduler eligibility: wide arithmetic and spills

Question: why is the admitted `vruntime_eligible` body slower than native,
and can ordinary compiler changes reduce its arithmetic and register spills?

Setup: retain RT's complete 135-original object; time the original global
body through direct native calls. Separate native/compiled KVM guests use
one image, TSC, identical initialized native queue/entity objects and three
resident copies. `avg_vruntime` is an unchanged control. Both functions are
admitted in WK's completed `150941Z` table of 208 admissions. This measures
RT's retained object, rather than recompiling all 208.

Median ns/call in 32-call windows, separate guests:

| Input | Native | Original compiled | Carry calculation | Carry + short multiply |
|---|---:|---:|---:|---:|
| No current entity, key 127 / load 1 | 3.75 | 14.06 | 12.19 | 10.00 |
| No current entity, key/load both 2^32 | 3.75 | 13.75 | 11.88 | 13.44 |
| Current entity, small operands | 4.69 | 20.31 | 19.06 | 16.88 |
| Current entity, large load | 4.69 | 20.31 | 19.06 | 20.00 |

Result: **36 complete-object admissions in ten KVM boots; 252,672 matching
timing windows / 2,835,840 timed source calls**. The two changes are:

* A carry calculation that keeps fewer partial products live. Both spill
  slots disappear: 16 B → 0 B; JIT body 707 B → 650 B. Paired copy savings are
  0.63–1.88 ns on eight selected inputs.
* A signed-32-bit operand guard selecting one 64-bit multiply; all other
  inputs retain the full-width calculation. Together with the carry change,
  paired common-case savings are about 3.44–4.06 ns. Wide inputs do not
  consistently improve. The short path alone slows the two wide cases.

Outlining moves the spills into a checked scalar helper and slows the
separate measurements; it is retained as an unsuccessful candidate.

What it teaches: improve the arithmetic representation before adding a call.
Spill removal is useful here, but its measured saving also includes shorter
arithmetic and one fewer saved register; this does not price spills alone.
Nine protected-read range guards and the compiler's NULL check remain.
No native call or loop occurs in this body. Every normal verifier check and
limit remains unchanged; no JIT, kernel or product-path code changes.

[Analysis](analysis.md), [U/V/P/RT handoff](handoff.md),
[medians/tails](comparison.csv), [paired savings](paired-savings.csv),
[code](code.csv), [frames](frames.csv), [RT entry-context checks](rt-context-admissions.csv).
Raw: `results/proto-sched-eligibility-body-cost-20261015-01/`.

Retained-object body coverage advances 73 → 74/135, with 61 untimed. Whole-set
cost ranking remains open. This experiment publishes zero real entries;
RT owns the set-wide switch, quiescence and rollback journal.

Reproduce: `run.py --out results/<unique-run> --stage build`, `image.py --out
...`, `run.py --stage variants`, then stages `native`, `compiled`, `clean`,
`fast`, `outline_control`, `outlined`, `reassoc`, `fast_reassoc`, `paired`.
Run `context.py`, `report.py` and `audit.py` with that output. Borrow RT's
inputs in place; restore this run's owned retained scratch when reusing its
diagnostic image. C++ performs all IR and BTF work; Python orchestrates and
extracts reports.
