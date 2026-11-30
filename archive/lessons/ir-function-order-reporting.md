# The first IR definition was not consistently the measured function

A report that inspects the first LLVM function can compare different functions after linkage changes reorder definitions. The guest result may be valid while the report's description of its code is wrong. Inspection must follow the actual function being measured. [Prototype](../../experiments/proto/archive/loops/loop-counter-width/analysis.md).

## What happened

On 2026-10-10 the loop-counter-width runner selected the first IR definition: the entry came first in static objects, while the recurrence came first in global objects. Its phi-width metadata therefore inspected different bodies. Commit `b83df6939e55d369513aee29b9976b6ad6e5fc7d` records `audit.py` selecting `recurrence` by name from saved IR. The corrected report retains the original summary and runner compressed under `results/proto-loop-counter-width-20261010/`. Guest programs, loads and native comparisons were unchanged. [Evidence](../../experiments/proto/archive/loops/loop-counter-width/analysis.md).

## Root cause

Definition order was used as function identity. Changing linkage invalidated that shortcut, although the recurrence's identity was already known. The saved IR comparison diagnoses a host-report error; it supplies no new verifier or execution result. [Audit](../../experiments/proto/archive/loops/loop-counter-width/audit.py).

## Options and trade-offs

Selecting the first function is cheap but unstable under extraction and linkage changes. Selecting the named target and checking its expected role costs a small amount of report logic and repairs this observed mismatch. A new product identity gate would add effort without protecting kernel memory or source semantics. Re-running unchanged guests would duplicate measurement; auditing retained IR can correct metadata while preserving raw results. This fits the design's honest measurement requirement and leaves stock verification and runtime performance unchanged. [Design](../../docs/design.md), [audit](../../experiments/proto/archive/loops/loop-counter-width/audit.py).

## Decision and rule location

The diagnostic [audit](../../experiments/proto/archive/loops/loop-counter-width/audit.py) selects the recurrence explicitly. The general evidence obligation remains in [AGENTS.md](../../AGENTS.md#execution-evidence); this is report repair, not a compiler admission rule. The original erroneous report remains evidence under `b83df693`.

## Notice it early

Print the selected function name alongside any IR property, and compare it across static/global controls before interpreting a width delta. If guest bytes did not change, distinguish a metadata correction from a new measurement. These checks catch the observed definition-order mismatch. [Control](../../experiments/proto/archive/loops/loop-counter-width/analysis.md).

## Related lessons

[Loop counter width](px2-loop-counter-width.md), [descriptor-ID drift](descriptor-id-drift.md), [first emitted failure attribution](first-emitted-failure-attribution.md).

## Native and prepared inventory ordinals

October 10 scoped extraction also found different inventories: prepared WK
ID 20935 names `inat_get_avx_attribute`, whereas canonical native ID 20935
names `get_eff_addr_reg`; the native target is ID 20924. The diagnostic
checked the emitted function name and did not execute or report the wrong
body. The [alignment CSV](../../experiments/v-verifier/NARROWED-OFFSETS-20261010.csv)
retains that diagnostic. Resolve the target against the inventory for the
actual input module; a prepared ordinal is not a canonical-source identity.
