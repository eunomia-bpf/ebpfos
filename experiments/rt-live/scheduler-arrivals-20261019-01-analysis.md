# A newly verified scheduler body now executes at its BusyBox-path entry

Raw: `results/rt-scheduler-arrivals-20261019-01/`. The common named interface
links **__accumulate_pelt_segments**, observes **4,642 actual calls**, unlinks it,
rolls back to its compiled binding and then restores native: **1→0→1→0**.
All5 entry-byte checks match,2 direct replacement targets decode,controller
errors0,and the native prefix restores. Six foreground workload windows match
the separately booted native Linux output. Continuous BusyBox process/procfs
checks pass in both guests. This is a scoped arrival check,not a whole-image
batch or a new per-call timing study.
[Function/cost status](../../archive/experiments/rt-live/scheduler-arrivals-20261019-01-data/live/functions.csv),
[restoration](../../archive/experiments/rt-live/scheduler-arrivals-20261019-01-data/live/readback.csv),
[background](../../archive/experiments/rt-live/scheduler-arrivals-20261019-01-data/background-summary.csv).

**Frozen WK checked union3,700→3,701 (+1)**,with one new scheduler and BusyBox-path
name. This is a union across scoped receipts,not3,701 simultaneous activations.
The function's positive counter establishes real-entry execution;aggregate
workload comparisons do not establish its individual return/state differential.
Per-call median/tail remain unmeasured. The removable counter is not an ordinary
binding operation and is not used to claim zero measured overhead.
[Headline](../../archive/experiments/rt-live/scheduler-arrivals-20261019-01-data/headline.csv).

The first check takes all4 new scheduler admissions outside the frozen gap plus
BusyBox choose_new_asid. All5 refuse preparation:three unsupported lock-context
transfers,double_rq_lock/raw_spin_rq_lock_nested/raw_spin_rq_trylock;dequeue_task's
native callback target set is not established;choose_new_asid's constant source
has unresolved native alternatives. Keeping the context tags unchanged matters:
equal lock-transfer declarations are not proof that a replacement implements
them. None of these five executes. [Every initial outcome](../../archive/experiments/rt-live/scheduler-arrivals-20261019-01-data/scheduler-new-offers.csv).

The second check takes all4 then-available unlinked BusyBox-path offers plus
sigprocmask/set_user_sigmask and the just-published in_group_p:7 originals.
Actual WK final units and owning field tables enter through `tools/rt.py intake`;
`compile` retargets and checks each against the retained newer runtime image.
Only __accumulate_pelt_segments emits. Two objects retain source-field layout
refusals,two retain unmatched task_struct storage types andtwo retain unresolved
native-text alternatives. No type/lifetime/context obligation is relaxed.
[All7 outcomes](../../archive/experiments/rt-live/scheduler-arrivals-20261019-01-data/outcomes.csv),
[refusal classes](../../archive/experiments/rt-live/scheduler-arrivals-20261019-01-data/refusal-classes.csv).

Shared `tools/rt.py batch --interface named --guest-jobs 2 --sample-size 1
--count-only` loads the one emitted member in KVM and reports every refusal.
Both guests use4GiB and4 vCPUs. Guest staging/boot/execution/export takes27.388s,
131.45 new links/hour for that bounded interval;host snapshot/preparation and
report readback are excluded. This is not sustained workstream throughput.
[Interval](../../archive/experiments/rt-live/scheduler-arrivals-20261019-01-data/throughput.csv).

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

## Fresh original credential component and actual remaining context refusal

The PELT step above landed as `2692bec35`. The follow-up resolves a plain list
of in_group_p,in_egroup_p andgroups_search through the same `tools/rt.py source`
entry. It compiles the original configured kernel/groups.c,retains the real direct
callee closures,anduses the matching newer source/header tree. All3 compile,
all3 complete objects admit in one KVM guest,andall3 prepare. The C file is byte
identical to kernel bb9c7a44d's original;its SHA256 is
4e7fb3087276596753cd95a1f0e1a27df1a3750165b719d535d4047fed7b0dd0.
The table's selected-unit hashes name individual extracted LLVM units,not that
shared C file. This repairs the stale final-unit image binding for the source
attempt;it is not a matched compiler-rule admission delta.
[Source outcomes](../../archive/experiments/rt-live/scheduler-arrivals-20261019-01-data/credential-sources.csv).

The initial source command names a retired optional native-registry path;LLVM
refuses that missing input before codegen. The existing source command resumes
at compilation without that optional override anduses the declared native set.
No prototype,provider or field contract is invented. The first combined runtime
catalogue then contains both the old in_group_p refusal andthe fresh source
candidate. The named service correctly refuses that ambiguous name. This is
an invalid experiment catalog,not an eligibility repair. A generic name-keyed
merge replaces the stale row with the expressly selected fresh source row.
The shared reader initially catches the duplicate andthen a missing synthetic
manifest id;the corrected9-name reporting manifest changes no executable or
KVM receipt. All diagnostic outputs remain raw.
[Source attempts](../../archive/experiments/rt-live/scheduler-arrivals-20261019-01-data/credential-attempts.csv).

The corrected native/compiled pair offers every member of that9-name catalog.
It revalidates andlinks groups_search plus the earlier PELT entry together,
then unlinks,rolls back andrestores2→0→2→0. All10 entry-byte checks match andall
six foreground windows equal native. **No further new names**:groups_search was
already counted. PELT records5,797 calls;groups_search records0. Native LTO
inlining is a possible reason for the absent groups_search calls,butthis run
cannot establish that attribution. No caller de-inlining or test-entry call is
introduced to manufacture coverage.
[Readback](../../archive/experiments/rt-live/scheduler-arrivals-20261019-01-data/groups-final/live/readback.csv),
[actual calls/cost status](../../archive/experiments/rt-live/scheduler-arrivals-20261019-01-data/groups-final/live/functions.csv).

Both newly prepared current-credential functions actually load andverify in the
replacement guest,but their cold binding returns EOPNOTSUPP/execution_context.
They stay native andreceive0 compiled-entry credit. Source inspection identifies
an implicit-RCU obligation:the verifier records a native-entry duty when a
non-sleepable BPF program queries its runner-provided RCU scope,andthe cold
binder rejects such an unprotected entry. The guest reply exposes no finer
subreason,so this is a code-based attribution rather than an observed auxiliary
flag. The early probe-helper hypothesis is not retained:the final read helper
contains a direct BPF load,not a probe_read_kernel call. No helper exception,
RCU waiver,extra per-call scope wrapper or verifier change is made.
[Every corrected refusal](../../archive/experiments/rt-live/scheduler-arrivals-20261019-01-data/groups-final/outcomes.csv).

An ordinary static launcher creates three files with primary,supplementary and
denied group permissions. The launcher starts two unprivileged BusyBox shells before waiting for either;
they inherit the parent's supplementary group vector and use different UIDs. They check
read access,actual cat output,denied reads,permitted/refused chgrp andretained
owned-file contents;the corrected workload also reads /proc/sys/kernel/pid_max.
All12,020 checks pass in the final pair(1,140 native,10,880 compiled). An earlier
pair passes13,248 checks without the extra procfs path. These are real filesystem
permission operations,notindividual replacement-function differentials;the two
new credential functions remain native. This does not extend the per-process
algorithm or usefulness claim. [Checks](../../archive/experiments/rt-live/scheduler-arrivals-20261019-01-data/credential-checks.csv).

There are7 KVM boots in this complete step:the first PELT pair,one3-object source
admission boot,the initial partial-catalog pair andthe corrected pair. All source
andruntime guards stay intact. Total new names remain1;scheduler298→299 and
BusyBox163→164 relative to the frozen WK baseline. Per-call distribution remains
unmeasured,andfull PoCs5/6 remain unaccepted. The next substantive credential
barrier is a checked native invocation/lifetime scope,not another wrapper or an
unverified claim that source admission implies safe ordinary-entry execution.
[Summary](../../archive/experiments/rt-live/scheduler-arrivals-20261019-01-data/summary.csv),
[boot census](../../archive/experiments/rt-live/scheduler-arrivals-20261019-01-data/boots.csv).

Replay the entire extract without new compiler or KVM calls:

```sh
python3 experiments/rt-live/scheduler_arrivals_analyze.py \
  --raw results/rt-scheduler-arrivals-20261019-01 \
  --out /tmp/rt-scheduler-arrivals-readback
```

The step input archive retains its frozen framework,selected IR/objects,controllers
andworkload sources. Fresh compilation/execution still requires the identified
retained compiler toolkit,SDK,native archive andimage;the bundle is not a complete
standalone Linux build. The output archive supports the pure evidence replay.


Runtime/source follow-up andextract are pushed in `5bc173cfa`. After36 core
CSVs reproduce byte-for-byte from SHA/CRC-checked archives both before andafter
expanded-original removal,retire3,660 own regular files/
6 symlinks(155,902,995 logical bytes).
The finished step's outputs.zip(4,110,962 bytes)is
the largest eligible inactive output archive andis retired first. The next
largest,late-offer outputs.zip(1,686,408 bytes),is also
retired after22 exact reader-table readbacks. Inputs,committed analyses/CSVs
andpublication receipts remain. The output-only replay commands above now
require the retired bundles anddescribe the pre-retirement state;no complete
historical output replay remains for either run. Both RT roots remain below3GB.
No borrowed SDK,compiler,image orother workstream's tree is removed.
[Retirement](../../archive/experiments/rt-live/scheduler-arrivals-20261019-01-data/retirement.csv).
