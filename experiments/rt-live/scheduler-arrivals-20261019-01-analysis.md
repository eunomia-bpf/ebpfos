# A newly verified scheduler body now executes at its BusyBox-path entry

Raw: `results/rt-scheduler-arrivals-20261019-01/`. The common named interface
links **__accumulate_pelt_segments**, observes **4,642 actual calls**, unlinks it,
rolls back to its compiled binding and then restores native: **1→0→1→0**.
All5 entry-byte checks match,2 direct replacement targets decode,controller
errors0,and the native prefix restores. Six foreground workload windows match
the separately booted native Linux output. Continuous BusyBox process/procfs
checks pass in both guests. This is a scoped arrival check,not a whole-image
batch or a new per-call timing study.
[Function/cost status](scheduler-arrivals-20261019-01-data/live/functions.csv),
[restoration](scheduler-arrivals-20261019-01-data/live/readback.csv),
[background](scheduler-arrivals-20261019-01-data/background-summary.csv).

**Frozen WK checked union3,700→3,701 (+1)**,with one new scheduler and BusyBox-path
name. This is a union across scoped receipts,not3,701 simultaneous activations.
The function's positive counter establishes real-entry execution;aggregate
workload comparisons do not establish its individual return/state differential.
Per-call median/tail remain unmeasured. The removable counter is not an ordinary
binding operation and is not used to claim zero measured overhead.
[Headline](scheduler-arrivals-20261019-01-data/headline.csv).

The first check takes all4 new scheduler admissions outside the frozen gap plus
BusyBox choose_new_asid. All5 refuse preparation:three unsupported lock-context
transfers,double_rq_lock/raw_spin_rq_lock_nested/raw_spin_rq_trylock;dequeue_task's
native callback target set is not established;choose_new_asid's constant source
has unresolved native alternatives. Keeping the context tags unchanged matters:
equal lock-transfer declarations are not proof that a replacement implements
them. None of these five executes. [Every initial outcome](scheduler-arrivals-20261019-01-data/scheduler-new-offers.csv).

The second check takes all4 then-available unlinked BusyBox-path offers plus
sigprocmask/set_user_sigmask and the just-published in_group_p:7 originals.
Actual WK final units and owning field tables enter through `tools/rt.py intake`;
`compile` retargets and checks each against the retained newer runtime image.
Only __accumulate_pelt_segments emits. Two objects retain source-field layout
refusals,two retain unmatched task_struct storage types andtwo retain unresolved
native-text alternatives. No type/lifetime/context obligation is relaxed.
[All7 outcomes](scheduler-arrivals-20261019-01-data/outcomes.csv),
[refusal classes](scheduler-arrivals-20261019-01-data/refusal-classes.csv).

Shared `tools/rt.py batch --interface named --guest-jobs 2 --sample-size 1
--count-only` loads the one emitted member in KVM and reports every refusal.
Both guests use4GiB and4 vCPUs. Guest staging/boot/execution/export takes27.388s,
131.45 new links/hour for that bounded interval;host snapshot/preparation and
report readback are excluded. This is not sustained lane throughput.
[Interval](scheduler-arrivals-20261019-01-data/throughput.csv).

Producer BTF is WK runtime358,a323c042d7afb2d1f84a81f98e74b64f79b7d4db9cecf95b3394dfcab11645b0.
Execution uses retained kernel bb9c7a44d/Linux7.1.8 and the same image in both
arms;LLVM18.1.3 and the retained checked entry toolkit are unchanged. This is
not a matched compiler-rule or verifier-admission delta. The inherited2,048
subprogram cap versus upstream256 remains;RT changes no kernel,verifier,budget,
native declaration,KOperation or ordinary-call path. The initial frozen framework
omitted the shared WK Python module;preflight fails before jobs. Restoring that
committed dependency repairs packaging;the failed preflight remains raw.

The next credential-source check is active separately and earns no result in
this publication. This global scheduler arrival supplies no new per-process
algorithm,usefulness price,layout migration or effect inversion. The prior
bounded two-group application benefit stays separate;full PoCs5/6 remain open.
