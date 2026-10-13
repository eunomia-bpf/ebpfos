# Typed target descriptors

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Describe registry targets by source identity/prototype; preserve actual code dependencies | Pending WK; two false clock initializer obligations removed | Six actual bodies retain instructions, operands and call attributes; 17 typed field targets match their metadata; real callback storage retained; indirect suite passes; no KVM |

The completed [BusyBox/CORE/image ranking](DISCARDED-ADDRESSABILITY-20261013.md)
puts delay first (844/1,586/14,977), then realtime clock (843/1,581/14,951).
The source check reads those five clock/delay bodies and `alarmtimer_init`,
which produces `alarm_base.get_timespec`. The realtime clock's registry
initializer users fall from three to one; Linux's marker remains for the
separately committed discard rule. Old code fails the descriptor control.
Field, global and parameter target descriptions resolve through the source
dictionary; actual callback values and ABI/closure checks remain unchanged.

Raw: `results/sc-typed-target-descriptors-20261013/` (compressed).
[Key CSV](typed-target-descriptors-20261013.csv). Current WK `184705` is
incomplete; the last completed headline remains 3,231 admitted / 2,987
closure-complete. No new native entry, closed set, full compiler run or
canonical copy.
