# SC: whole-image call target sets

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Pair static-call key and callback reads by source object | No per-rule credit | Not executed |
| Retain source input bounds and checked unit-increment write intervals | Pending WK | Not executed |
| Specialize immutable callback-array inputs using their native element contract | Pending WK | Not executed |
| Retain containing source records across identity pointer PHIs, including callback overlays | Pending WK | Not executed |
| Attribute indexed record/array writes using complete native alternatives and source index bounds; empty member intervals stay empty | Pending WK; correctness repair | Not executed |
| Retain whole-object code-transport marks through indexed addresses and pointer merges | Pending WK; correctness repair | Not executed |

The array control reproduced an omitted callback effect: an unbounded
`inbounds` member index could reach an adjacent callback while the compiler
reported data and an empty callback domain. Source bounds now precede array
projection, including signed extension of narrow indices. Bounded indices
remain accepted. Existing static/indirect compiler controls and final array
index units pass. In six focused core writers, nine unsafe exclusions reopen:
**77 of 217 stores** remain unresolved; all **587 pointer-value rows** and
existing callback scopes are unchanged. No additional target set closes.

APIC read (**8,923 compiled closures blocked**) and clock read (**8,918**)
remain first in [the ranking](PRIORITY.md). Latest completed WK 212020:
**2,829 own-body / 2,602 closure-complete**, no SC-owned admission losses;
**2,168 indirect / 139 binding** barriers. Acceptance awaits WK's next full run.
No SC full run or execution claim.

Focused replay of WK's seven observed target verdicts: both APIC targets are
closure-complete; only `read_tsc` is among the five clock targets. The others
retain port I/O, segmented storage, callee or external-data barriers, listed in
[PRIORITY.md](PRIORITY.md). Unknown source effects still prevent closing either
target set. No admission credit from this replay.

Raw: `results/sc-array-index-effects-20261010.tar.gz`
(`baseline-control.json`, `final-control.json`, `checks.json`, frozen sources,
focused C++ comparisons, compiler-control logs). Earlier source effects:
`results/sc-indexed-code-erasure-20261010.tar.gz`,
`results/sc-array-member-effects-20261010.tar.gz` and
`results/sc-record-instance-effects-20261010.tar.gz`.
Ranking: `results/sc-core-container-effects-20261010.tar.gz` (`priority/`).
Target verdict replay: `results/sc-hub-verdicts-20261010.tar.gz`
(`verdicts.json`, `hubs.json`, `checks.json`, `summary.json`).
