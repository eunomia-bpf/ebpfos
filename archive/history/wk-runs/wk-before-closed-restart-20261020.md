# Superseded WK status before compiled-callee restart

Historical native-boundary and runtime-substitution results; retained verbatim below. They do not establish the current all-compiled design. Captured before the 2026-10-20 restart.

# In-place coverage, call cost and agent evolution

<!-- WK REAL ENTRY -->

**Whole image: 3,707/20,965 functions linked in place.** ≥284 witnessed at real entry across waves. Cost: mprotect path 1.068–1.177× ordinary syscall loop (memory predicate); binding unmeasured. [All scoped costs](linked-coverage/scopes.csv).

Since the last distinct value **3,700→3,707: +7/−0 linked; witnesses +2/−0** (RT +1, V +6). [Named changes and loss owners](linked-coverage/headline-rounds.csv).

[Link-gap intake](../rt-live/link-gap-analysis.md): frozen 1,735 offers: 394 links, 709 entry checks (argument-zero 220), 338 missing native entries, 294 runtime refusals. [Current named join](linked-coverage/link-gap-classes.csv): 504 entry checks (argument-zero 207), 146 runtime refusals; **328 missing-native-entry functions counted separately**. [RT caller evidence](../rt-live/entry-contract-20261018-01-analysis.md): 7 have statically linked direct callers; inlined-body execution remains unestablished. Later links supersede frozen refusals.

P/SC context tightening, WK recount: **46 historical linked names withheld pending fresh body/entry readmission** ([source receipts](linked-coverage/context-receipts-withheld.csv));this is an eligibility withdrawal,not 46 newly observed verifier rejections.

Secondary cuts (intersections of the whole-image union):

| Scope | Linked in place | Running at real entry | Per-call cost against native |
|---|---:|---|---|
| Target kernel/sched | 299/827 | ≥74 witnessed (any wave) | 2 measured syscalls: 0.99–2.26× (priority_max unstable); binding unmeasured |
| VFS core fs/*.c | 226/1,684 | ≥31 witnessed (any wave) | prctl 1.02–1.04× syscall; binding unmeasured |
| BusyBox paths | 164/1,012 | ≥137 witnessed (any wave) | prctl 1.02–1.04× syscall; binding unmeasured |

[One named union](linked-coverage/analysis.md):RT2,481 +1226 distinct scoped workstream names;scheduler +29 logic/0 trace wrappers. Sources/images remain scoped;largest common cohort RT2,481,not the union. Compiled witnesses stay source scoped;instrumented spans are not binding cost.
<!-- END WK REAL ENTRY -->

Open-boundary whole image: **3,698 own admitted /8,576 compiled /15,104 completed of20,965**;5,861 pending. [Immediate RT list/CSV](open-image/wk-open-image-20261019T194106Z/analysis.md). Checked native callees;compiled closure/entry execution separate.

unverified: hint-able 2,080 / not hint-able 2,432 / unknown 366; hint ceiling 2,080 additional (conditional upper bound; later stops censored; 15,104/20,965 measured). [Classification](../../docs/history/wk-runs/wk-open-image-20261019T194106Z-hint-triage/analysis.md).

**Last full census:** 11,229 compiled / 4,643 own admitted / 4,570 complete loads; own +46/−75 and complete +53/−77 versus its predecessor. [All 20,965 matched verdicts and loss owners](open-image/wk-open-image-20261019T033119Z/delta/analysis.md).

Current emitted closure: [prefix artifact audit](open-image/wk-open-image-20261019T194106Z/closure-prefix-expanded/analysis.md):1356 closures/15104 measured names;1342 exact reuse,0newKVM/links. Matched prefix 1356→1356 (+0/−0). Source andlinked-artifact closure unproved;prior full1599 isdifferent population.

[P9 epoch delta](open-image/wk-open-image-20261019T194106Z/delta/analysis.md): **Current epoch prefix: 15,104/20,965;8,576 compiled/3,698 own/3,652 complete loads.** Matched compiled +0;own +31/−5,complete +33/−5;2274 position changes. Scheduler logic +0/−0;trace wrappers +1/−0. [Losses/stops/owners](open-image/wk-open-image-20261019T194106Z/delta/regressions.csv). Recipes differ,not isolated rule effects. Same aa8331 image,4CPU/4GiB,1M budget;inherited2048 subprogram cap versus upstream256. 5,861 pending,excluded from losses. [P9 load use](open-image/wk-open-image-20261019T194106Z/delta/cache-use.csv):3,280 reused/5,294 fresh verdicts;2 stop before load.

[Current complete-object first causes](open-image/wk-open-image-20261019T194106Z/delta/complete-first-causes.csv),11,452 measured failures;ranked by normalized cause;idioms only a breakdown:

| Cause | Functions | Owner |
|---|---:|---|
| Missing checked outside-original binding | 3741 | P |
| Source/native FUNC_PROTO ABI mismatch | 1462 | P |
| Native pointee restriction | 964 | V |
| Live allocation lacks kernel storage | 892 | U |
| Reference/trust obligation | 699 | U |
| Native reference size unavailable | 328 | V |
| Inline asm | 99 | P |
| Unimplemented opcode | 4 | U |
| Dependency not compiled | 0 | P/U/V/SC (callees) |

Dependency0 is the open-boundary recipe. [Source-only callee ranking](../../docs/history/wk-runs/wk-source-dependencies-20261019T0336Z/analysis.md): queued_spin_lock_slowpath blocks4,765 compiled/571 BusyBox roots;counts overlap,not predicted admissions. [Current scheduler gap](open-image/wk-open-image-20261019T194106Z/scheduler-current-gap/analysis.md):368 names;btf_prototype: native argument pointee must be scalar or a scalar-only struct 90(V),historical link refusal: entry_check 43(RT/P),ownership: # must be referenced or trusted 33(U). Prior link refusals/artifacts stay distinct. [Pipe cut](pipe-current-refresh/analysis.md):40/44 compiled,11 own,2 closures,0newlinks.

**Admission losses:** pinned epoch retains2 inode wrapperPC25 stops(V/P). [V’s exact-object scoped recovery](../eval/admission-losses-20261019/analysis.md):2/2 admit,768 capable calls;privilegedunwitnessed. Both names already linked,0newnames;no backfilled full-epoch recovery.

**BusyBox:** 947/1,012 measured;711 compiled/172 own/170 complete loads,declared-native calls satisfied. **Own +1/−0;complete +1/−0.** Past classes: Reference/trust obligation 1;10 cause/288 position changes. [Each first stop](open-image/wk-open-image-20261019T194106Z/delta/functions-01.csv);[crossings](open-image/wk-open-image-20261019T194106Z/delta/admitted-past-class.csv). 80% target810;linked counts above;entry withdrawal remains separate.

**Main usefulness:** [Loop and all applications](../eval/usefulness-main/RESULTS.md): global memory policy35.817%,48/48 wins,kept5000;14.697s current charge/32.008s credit,61.844s cumulative round charge unrepaid. Packaged SQLite process loop6.754–9.213%,0/3keeps;30000 future pairs native;248.446–251.041s charge/21.673–28.905s credit. CPython accounting12.6–15.8%,0/3keeps;3072 future jobs native. Private inner-helper process selection andbroad profitable deployment remain open.

**Latest application proposal:** [32scan/100lookup SQLite](../eval/sqlite-scan-heavy-agent-20261019/analysis.md): Scan-heavy SQLite: 2/3 predeclared pairs complete (1 interrupted, unpriced); matched native-policy benefit 8.142–9.049%, 0/2 measured keeps, future pairs 0 selected/20000 native; charge 2434.292–2434.520s versus credit 119.271–151.436s. Existing graphs,0newtargets/names;ordinary/API scopes separate,isolated binding/pause open.

**Costs and limits:** [U body costs](../eval/overhead/scale-analysis.md):229/279 current comparisons,scoped images/sets;binding unmeasured. [Matched mprotect](../eval/mprotect-path-cost-20261019/analysis.md):unchanged/native1.068–1.177×;policy0.416–0.428× intentionally reduces VMA work. Accounting batch/native0.422–0.438×;API0.500–0.559ms. These are syscall-loop/API prices;isolated binding/pause andprivate inner-helper selection remain open. [All application trials and costs](../eval/usefulness-main/RESULTS.md).

Disk: P9 cache about190/200 GB,collector active;two newest full raw corpora retained. Older [units/load objects](open-image/wk-open-image-20261019T033119Z/intermediate-retirement.csv) retired4,900,716,544 allocated path bytes after1,022 exact pushed extracts;all20,965 verdicts reproduce. Eleven inactive scoped corpora retired37031936 path bytes after pushed extracts. One active census build<3GB;finished SQLite build/raw retired287539200 allocated path bytes after pushed analysis/22-table replay;inactive staging retired287203328 path bytes after48pushed extracts;canonical assets borrowed. Cleanup receipts pushed;allocated path bytes are not net reclamation.
