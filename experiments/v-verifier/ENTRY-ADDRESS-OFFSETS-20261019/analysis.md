| Rule applied / group | Functions newly admitted | Differential test |
|---|---|---|
| Preserve address-word inputs at entry; all 3 unbounded ordinary-memory offset refusals | Advanced 3, entry admissions +3, newly linked 3, lost 0; body admissions 3→3 | Existing VT ioctl control: 130 compiled calls, 384 matching state checks |

Raw: `results/v-entry-offsets-20261019/`. [Functions](functions.csv), [identities](inputs.csv), [switch readback](runtime/live/readback.csv), [frozen union 3,619→3,622](runtime/headline.csv). New links: `intel_pt_validate_cap`, `rcu_segcblist_get_seglen`, `validate_page_before_insert`. Scheduler linked in place remains 297/827. WK's next full-run body-admission delta is pending.

This applies U's landed beff0a7e0. The rebuilt packet pass also contains P's b927f8734; only those two committed dependencies differ from WK's frozen pass. All 43 [source dependencies](compiler-dependencies.csv) match recorded revisions. Both arms use identical incoming bytes, image, catalog and other tools. Body instructions and writer authority are unchanged. Already-scalarised read inputs remain words at entry; their checked readers retain the memory-access obligations. Verifier semantics, image, registration, per-CPU lowering and inherited limits stay unchanged.

RCU/Intel each gain one NULL guard where the scalar input lacks a non-NULL proof: root checks 1→2 each; page validation 8→8. Entry slots: 10→13, 74→77, 85→85. Cycles are unmeasured. The VT control has 6 guard sites including private readers. [Counts](functions.csv).

The shared pipeline retains the previous palette link in 4→0→4→0, with 20 matching byte checks and zero controller errors. New targets have 0 observed calls. The [VT differential](differential.csv) uses existing kernel callers and checks VT state; hardware DAC contents are unobserved. Static image readback finds 0 direct call/jump references to RCU/Intel entries and 3 to page validation; indirect calls are outside that count.

After 32f01f001 was pushed, retired the completed owned build and raw results; [counts](retirement.csv). No canonical input was copied or removed.
