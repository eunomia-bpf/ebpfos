# Coverage: installed and observed scheduler code

Raw: `results/ev-eval-20261016-01/`, all four KVM arms. The same retained
184-entry selection loads twice and binds at real native Linux entries in
both compiled arms. Its 143 scheduler originals are **17.29% of 827** source
functions in the target scheduler census; 41 other entries span eleven other
source groups. [Module counts](modules.csv), [every function](functions.csv),
[actual guest/image identity](identity.csv). The fixed scheduler denominator
comes from [WK's cut](../../wk-module-cut/README.md), not a new batch.

The framework's nofault entry-byte observations match all 184 second-version
targets and all 184 restored native prefixes in each compiled guest. They
establish installed bindings. Removable entry/exit observers select 16
scheduler originals and observe **15**, including the newly linked
`account_system_time` and `place_entity`. `group_balance_cpu` has no observed
call. All unselected entries retain zero *measured* hits in the CSV; their
execution remains unknown. These counts cover the complete guest measurement
window, including setup, switching and CPU hotplug; they do not identify which
calls were caused exclusively by BusyBox. `task_tick_stop` can execute during
publication. An observed entry is not an executed transitive closure.

Both compiled versions execute under existing Linux callers; no synthetic
source-function entry is used. BusyBox, RR-worker and syscall/pipe output
matches native in 32 fixed runs of each workload across the four arms. That
is application-level bounded evidence, not a per-function state differential.
Native dependencies remain. Most scheduler functions are still native; this
does not establish a complete scheduler, BusyBox kernel or whole-kernel
replacement. The image's inherited 2,048-subprogram limit also prevents an
upstream-budget admission claim.

Next experiment: extend removable observation to the rest of the installed
set as RT grows it, retain unobserved functions explicitly, and separate
workload phase hits from publication-induced calls. WK continues to own
source compilation/admission denominators; this workstream runs no whole-image batch.
