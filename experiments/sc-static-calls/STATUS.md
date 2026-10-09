# SC: whole-image call target sets

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Pair static-call key and callback reads by source object | No per-rule credit | Not executed |
| Retain source input bounds and checked unit-increment intervals for native write spans | Pending next full WK run | Not executed |
| Forward core pointer loads from available stored/loaded values (not installed) | 0; no compiler change | Not executed |

Focused canonical comparison: **4 allocation stores** cease to be globally
unattributed. All **96 stores** in the two leading allocation/scheduler writers
retain their prior classifications or improve; native pointer identities are
unchanged. **45 stores remain unresolved**, including all 19 scheduler sites.
The rule preserves callback crossings, unknown/public/address-taken inputs,
missing source operands, negative/endpoint seeds and skipped endpoints.
Compiler controls and LLVM verification pass; the earlier compiler fails the
new positive interval control. No separate whole-image round was launched.

APIC read (**8,923 compiled closures blocked**) and clock read (**8,918**)
remain first in [the ranking](PRIORITY.md). Both bindings remain open; this
step narrows source write effects. WK 181325: **2,809 own-body / 2,584
closure-complete**, no SC-owned admission losses. Acceptance of this change
and differential execution await WK's subsequent full run.

Raw: `results/sc-hub-key-uses-20261009.tar.gz`: `summary.json`, matched
selected-function classifications, source-call intervals, frozen C++ sources,
compiler/control logs and suite logs. Canonical IR/BTF stay in place.
Earlier pairing: `results/sc-paired-source-updates-20261009.tar.gz`.

Focused C++ check: **0/79 pointer loads** in the two writers and APIC/clock
read paths can be forwarded within a block or through a single-predecessor
chain. All four functions remain unchanged and pass LLVM verification.
Matching tree/list node types does not establish their containing objects;
public inputs and opaque writes remain open. Raw:
`results/sc-core-load-producers-20261009.tar.gz` (`summary.json`,
`verified-producers.jsonl`, C++ query, frozen dependencies and logs).
