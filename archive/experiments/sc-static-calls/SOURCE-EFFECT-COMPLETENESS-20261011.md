# Source-effect completeness

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Keep static and indirect bindings open while source definitions remain unmaterialized; report body availability accurately | 0 claimed; WK pending. Ten false scoped closed sets removed; 374 static bindings retain missing effects | Ten actual CORE/hub bodies LLVM-verified, source IR unchanged; both compiler suites and eager/lazy boundary control pass; no KVM |

[Key data](source-effect-completeness-20261011.csv). The prior ten-body query
left 20,955 definitions unread and nevertheless closed the clock set. Two
calls lowered after the native-graph rule; the repaired partial scan lowers
none and preserves all known targets and prototype verdicts. CORE reach
counts in the CSV are overlapping roots from M2 `132432`, not admissions.
APIC/clock remain the leading completed WK blockers (12,131/12,126 roots).
WK's completed production count remains **2,957 own-body / 2,735 closure**;
its later loop-plugin replay is **2,962 / 2,734**. No SC-owned loss is reported.

Raw `results/sc-core-call-contracts-20261011/`, compressed after publication
as `results/sc-core-call-contracts-20261011.tar.gz`, retains commands, canonical
input references, inherited compiler identities, frozen repaired source,
paired queries and compiler controls. This fixes a partial-reader correctness
bug; it predicts no gain for fully materialized WK input. No image round,
closure fixture, verifier load or source execution was run.
