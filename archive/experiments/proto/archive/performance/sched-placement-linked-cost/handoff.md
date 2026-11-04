# U / V / P / RT handoff

U: the largest demonstrated linked-body gain is still the wide divider.
The C++ transformation in `shape.cpp` invokes the exact recurrence/range
recognizer from `sched-cputime-body-cost/shape.cpp` on RT's already-linked IR:

```text
if factor_a <= UINT32_MAX && factor_b <= UINT32_MAX && divisor != 0:
    quotient = (factor_a * factor_b) / divisor
else:
    quotient = checked_wide_product_quotient(a, b, divisor)
continue original monotonicity, stores, outputs and unlock

checked_wide_product_quotient(a, b, divisor):
    high, low = original limb multiplication
    if high == 0 && divisor != 0:
        return low / divisor
    return original 64-round restoring quotient
```

The helper has three i64 arguments, i64 return, GLOBAL linkage and no memory
effects or native calls. It carries its full original loop. No saved external
continuation, private state map, new error result or execution cap is added.
The range proof checks the actual high expression and low product, not SSA
names. Both corrupted-expression controls still refuse on this linked input.
Small/edge products fall182–186→27–28 ns, large factors with zero high half
183→33 ns; wide inputs stay about184 ns. Keep the wide regression/tail data
when deciding a generic lowering policy. A faster full-width divide is still
open; no new hardware operation is introduced here.

U/P: inline the placement call to
`avg_vruntime`. Inline its actual compiled body, retaining its stores and
guards, then ordinary InstCombine/GVN/SimplifyCFG. All other entries remain
available for independent callers. Native placement and the original BPF parent each retain one
call to this callee. This prototype inlines the BPF call only and
reduces static frame operands16→6, while spill frame stays24 B. Input median
gains0.63–3.13 ns, parent code705→1,091 B; whole-object text grows386 B because
the independently exported callee remains. This is a measured pilot selection,
not a proposal for function-name cases in the compiler. Select source callees
using effects, caller growth and actual register/frame costs. Inlining does
not authorize new field writes or caller object assumptions.

V: all four complete objects pass both normal syscall and non-sleepable
replacement loads with the exact same356 rows. Original141 functions check
at17,615 instructions; combined142 at20,228. Every ordinary limit/check stays
unchanged. The scalar helper has no field authority. Do not reproduce the old
inlined range-path million-instruction failure by lifting the budget; the
separately checked scalar callee is the measured decomposition. No native
inside-scheduler fallback is used.

P: baseline whole121 has ten spilling roots /176 B; combination leaves152 B
in originals and zero in its new helper. Accounting56→32 B is not isolated
from skipped arithmetic. Placement's24 B remains despite fewer references and
one fewer call. No universal per-spill, per-guard or per-native-call price is
derived. Prior [CPU-sum sharing](../sched-cpu-sum-loop-cost/handoff.md),
[bounded record-reader inlining](../sched-frontier-record-cost/handoff.md),
and [NULL/divisor controls](../sched-global-state-cost/handoff.md) retain their
own compiler/image/measurement cohorts; do not add their gains blindly.

RT: baseline ELF equals your published timed-component object byte-for-byte.
The four variants preserve all121 originals, native physical signatures, real
global/per-CPU bindings and356 pre-load write declarations. The C++ pass is
the reproducible shape; borrow the same frozen source then run `shape` and
ordinary `llc`, and reuse your emitted-entry plan with complete load/context
checks before publication. The combination adds one internal scalar symbol;
it is not a new native binding. Other119 original BPF bodies match after
function-address resolution; only the two measured bodies change. No L1 load
interface limit blocked these checks.

Your [published switch](../../../../../../experiments/rt-live/timed-group-analysis.md) still owns
**118 active together**, one journal and BusyBox rollback. Our two diagnostic
static-call cells do not update real entries, extend your workload
differentials, prove all-task quiescence or improve your active count. Native
and BPF bodies here use one TSC in the same diagnostic image. Only their
controlled body intervals should be compared with each other.

Coverage now has99 historical names in the121 object, including placement;
22 have no controlled timing, three always trap. The next useful returning
targets include `__cond_resched_lock`, `balance_push_set`, the newly added
timed-loop bodies, and accounting/init bodies still marked0 in coverage.
RT's current workload observations can prioritize those fixtures, but cannot
replace same-input native comparisons or a complete dynamic cost ranking.

Finished raw output was retired after the measurement commit was pushed;
[cleanup record](cleanup.md) retains the removed path and byte count.
