# Remaining original callees in the overhead study

Six original configured Linux functions were selected from actual missing
imports, without a whole-image batch. Five compile; `ktime_get_real_ts64`
stops at an unresolved indirect clock read in its original source. The first
four complete-load attempts all refuse at their next missing import:
`ns_to_timespec64`, `default_wake_function`, `kmem_cache_alloc_noprof` and
`ns_capable_noaudit`. These are dependency failures, not measured function
costs. [Every attempt](source-outcomes.csv).

The original integer converter `ns_to_timespec64` compiles and admits. A
checked source join of that definition into the original coarse-time reader
then compiles and admits the complete reader. Joining that reader into the
previous atime graph preserves both original ID-mapping helpers. The complete
atime load advances to the next missing import, `ktime_get_real_ts64`.
That fine-time reader still needs the actual source clock-callback targets;
no callback, clock value, native service or return result is substituted.
[Actual joins](joins.csv).

Three KVM boots perform the scoped load attempts. Eight root/graph attempts
cover six distinct source functions plus the previously selected atime
caller; seven compile and two admit. There is no new native-entry execution,
per-call price, workload window or compiler rule in this step. The preceding
[compiler differential](../opaque-source-records/analysis.md) remains separate
from these load-only outcomes. The remaining dependency graph is visible in
the table rather than counted as completed compilation or timing coverage.

Raw: `results/u-overhead-source-next-20261019/{source,timespec,real-time,joined-source}/`
contains every build command, source refusal and compressed KVM transcript.
`selected-inputs.zip` retains only the selected source/terminal IR, objects,
field authorities and joined graphs. `report-inputs.zip` retains the extracts
and their reader. Source commands use the frozen RQ2 orchestration, LLVM18.1.3,
the compiler snapshot recorded in
`results/u-overhead-reg-not-init-20261019/compiler-source.tar.gz`, and the
source linker from
`results/u-overhead-unused-source-records-20261019/identity-source.tar.gz`.
The inherited L1 Linux7.1.8 image and verifier budgets remain unchanged.
No canonical IR, BTF or image is copied. Source annotations added: **0**.

Current RQ2 coverage remains **218/279 body comparisons**,61 missing prices,
196 main KVM boots and4,308 passing workload windows. These three admission
boots are excluded from the main totals. The [remaining-outcome table](../../../../../experiments/eval/overhead/scale-current-stops.csv)
now also includes the latest opaque-source and atime stops, retaining their
protocols alongside the earlier failures.
