# Complete BusyBox closure worklist: wk-20261013T184705Z

The union of all **1,012 traced BusyBox closures contains 8,639 function bodies**: 8,310 originals and 329 auxiliaries. **845 admit their own body** (814 originals +31 auxiliaries); **7,794 do not**. Of the latter, **19 are provided native bodies**, which receive no eBPF admission credit. The remaining **7,775 bodies lack admission**. There are also **258 unavailable call/binding targets** outside the recorded function inventory.

The [complete 8,897-name CSV](functions-01.csv) includes every body and unavailable target, its normalized cause, owner, paths blocked, own-body state, and membership in the 80% repair set. Separate `closure_cause`/`closure_owner` columns retain SC's open-call work without replacing a body's own failure. [Cause groups](causes-01.csv) rank normalized causes by function count; [counts](counts-01.csv) retain every headline. The 5,913 dependency-blocked bodies require a real recheck after their callees compile; they are not 5,913 established independent compiler bugs.

| Owner | Bodies lacking admission | Unavailable targets |
|---|---:|---:|
| P/U/V/SC, dependent callees | 5,913 | 0 |
| SC | 1,031 | 252 |
| V | 596 | 1 |
| U | 198 | 0 |
| P | 37 | 5 |
| Total | 7,775 | 258 |

SC also owns the recorded indirect-call obligations on 1,264 bodies, including 234 compiled bodies whose own check stopped at a missing callee. These overlap the table's body counts. The single compiled auxiliary with an indirect source edge lacks a retained own-body failure diagnostic; its known source-edge obligation stays explicit rather than becoming an invented verifier rejection.

**The smallest repair set in the recorded graph is 7,227 functions plus 248 unavailable bindings**, yielding **810/1,012 paths**. The CSV's `greedy_80` column marks the entire set, so each workstream can take its complete share. [Greedy steps](greedy-steps-01.csv) and [all path outcomes](paths-01.csv) make the selection reviewable. Function repair means obtaining own-body admission, closing its source-call obligations, and establishing actual native imports where required; unavailable targets need a complete compiled closure or an actual native import. Admission alone, leaving open call/binding edges unchanged, can close at most **147 paths** in this graph.

The greedy algorithm first selects mandatory blockers, then adds the remaining closure package with the lowest repair count per newly completed path. Three native-only trace roots retain their published ineligible status. Of the other 1,009 paths, at most 199 may remain blocked: **7,461 obligations are therefore mandatory** (7,213 functions +248 targets). They close 796 paths. Each of the 213 remaining paths has a distinct required nonmandatory function, recorded in the [lower-bound witness CSV](lower-bound-witnesses-01.csv). For 212 paths it is the root itself; `mmap_action_prepare` requires the non-trace `map_kernel_pages_prepare`. Reaching 810 thus requires at least 14 additional functions. Greedy adds exactly 14, matching the lower bound. This proves the count for the frozen dependency model; future compiler output can expose additional dependencies or rejections. It supplies no new admission, replacement execution, or boot claim.

Inputs are the completed run's `functions.tsv.gz` (source plus emitted-call edges), `per-function.jsonl.gz`, `summary.json.gz`, and `experiments/m2-busybox-set/canonical-executed.tsv`. Only compiler-recorded native edges satisfy calls. Auxiliary statuses are recovered from **17,239 retained verdict receipts**, whose named successes reproduce all **42 admitted auxiliaries** in the completed audit; 31 lie in this union. Recorded MC/ABI causes refine six generic external-target labels.

Raw calculation, recovered cache evidence, source scripts, and independent checks: `results/wk-20261013T184705Z/busybox-worklist-readback/`. The independent reverse fixed point confirms 60 current, 796 mandatory-set, and 810 selected-set closures, checks every witness, and validates the full CSV partition. Its counterexamples reject crediting three native roots from empty blocker sets and interpreting an indirect-edge label as a compilation failure. The [analysis tool](../../../archive/experiments/wk-busybox-worklist/analyze.py) launches no compiler or guest. No new batch was started for this work; the running `221458Z` inputs remain fixed.
