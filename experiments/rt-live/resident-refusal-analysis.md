# Preserve an admitted resident when its offered update fails to load

**254 functions linked in place together:212 kernel/sched plus42 across11
other source modules;65/1,012 canonical BusyBox members.** No new function
name is added. The fix recovers the one resident lost in the
[253-entry rejected-update control](native-forwarder-refusal-analysis.md).
[Functions and cost columns](../../archive/experiments/rt-live/resident-refusal-data/functions.csv),
[modules](../../archive/experiments/rt-live/resident-refusal-data/modules.csv),
[before/after policy](../../archive/experiments/rt-live/resident-refusal-data/selection-policy.csv).

The old cold controller required both prepared versions to load before binding
either. A refused second version therefore discarded its independently admitted
first graph. The generic controller now keeps that first immutable graph in
both journal slots when the offered second load fails. The normal L1 entry,
prototype and ABI checks still run on the selected graph. If the first load
fails, the offered version cannot make it eligible. No source-function case,
new native fallback, runtime adapter or extra call-path operation is added.
This change covers paired preparation; already-seen names in later snapshots
remain deduplicated, and cold-binding failures are not relaxed.

The same actual mutex candidate still refuses with `-22`: a typed real global
is not yet a trusted native-call argument. Its original graph now stays linked.
Both generations name the same admitted program/target; actual JIT bytes and
export tables agree. The rejected verifier log and load result remain visible.
The collector selects the retained first artifact, marks the offered update
unaccepted, and never exports rejected code as current. Every one of the254
ELF/authority/final-IR triples remains identical to the prior ready manifest,
including the13-instruction atomic reduction and operand-stability correction.
[Refusal and actual selection](../../archive/experiments/rt-live/resident-refusal-data/refused-update.csv),
[all retained triples](../../archive/experiments/rt-live/resident-refusal-data/retained-triples.csv).

Raw: `results/rt-resident-refusal-20261016-01/`. Three fresh owned four-vCPU/2GB
KVM boots run native Linux separately, normal switching and forced failure.
Each compiled arm keeps254 active together and restores254. Each reports the
one expected offered-load refusal, one retained resident, zero cold errors and
zero controller errors. Two journals hold230 initial entries and24 arrivals;
this is not one whole-module journal or complete scheduler replacement.
All3,920 entry-byte checks pass: direct JMP targets, invalid-wave preservation,
version updates, reverse rollback and native-byte restoration.
[Arms](../../archive/experiments/rt-live/resident-refusal-data/arms.csv), [journals](../../archive/experiments/rt-live/resident-refusal-data/journals.csv),
[entry bytes](../../archive/experiments/rt-live/resident-refusal-data/entry-bytes.csv).

Native completes two BusyBox blocks. The normal arm completes29, including
two at254; forced failure completes24 plus279 partial bytes. Every complete
body matches separate native Linux; partial output gets no complete-block
credit. [Workload](../../archive/experiments/rt-live/resident-refusal-data/workload.csv). Source scheduling data
and layouts remain in place. Existing stop-machine publication and retained
old graphs do not establish whole scheduler-stack drain, physical retirement,
source-effect undo or layout migration. The historical image still has its
2,048-subprogram cap; this is not pristine upstream256-budget evidence.
No verifier, kernel, JIT, budget, KOperation or bytecode change is made.

The code reader also fixes an observed address-resolution error: native
__mutex_lock_slowpath is at0xffffffff815d6160 in the actual L1 ELF and
0xffffffff815d5fa0 in the separate oracle. Resolve JIT native calls against the
execution image, then dump the named body in both images. Short native tail
jumps are decoded too, and straight-line forwarding chains lead to their real
body. Actual source callers are dumped from both images. There are898 decoded
instructions and two aligned oracle caller edges; these are possible static
paths, not an observed stack or execution of every instruction.
[Body extents](../../archive/experiments/rt-live/resident-refusal-data/code-counts.csv),
[every instruction](../../archive/experiments/rt-live/resident-refusal-data/instructions.csv),
[transfers](../../archive/experiments/rt-live/resident-refusal-data/calls.csv),
[callers](../../archive/experiments/rt-live/resident-refusal-data/native-callers.csv).

The retained mutex root is17 instructions/66B against native9/44B. Its slow
path still has the nine-instruction/27B independently checked forwarding body.
[Every remaining extra/glue instruction](../../archive/experiments/rt-live/resident-refusal-data/remaining-instructions.csv)
identifies entry landing/padding/frame work, the argument copy, absolute global
load, explicit atomic-result test, frame teardown, forwarding instructions and
the source-entry JMP. The table includes the duplicated landing after the
retained native entry; the earlier8-instruction root-body difference excludes
that outer entry. The nine forwarding instructions occur only on the slow path.
The original Linux slowpath's four setup instructions lead to __mutex_lock's
423 static instructions in both images; those are shared Linux behavior,
not423 instructions of framework overhead. The failed direct candidate has no
JIT. No remaining check/frame is deleted without its missing proof, and this
cold-path repair claims no body or latency reduction.

Per-function execution hits, source return/state differentials, failed
individual differentials and median/tail costs remain unmeasured in this RT
run. All cost columns are blank and new timing samples are zero; EV's separate
observations remain separate. Both arms retain TSC. The bounded workload and
byte checks do not establish a few-nanosecond cost or arbitrary-source semantic
proof. Separately loaded compiled graphs still retain their local imports.

Exact controllers, final source/readers, real failure inputs and complete guest
output are retained. The operational controller is
`.build/rt-whole-scheduler-20261016-01/arrivals/controller-resident`.
An initial host extraction used WK's expanded1,057-member source list and
reported66 members; it was discarded and rerun with the frozen canonical1,012
path cohort, restoring65. This was extraction drift, not new execution coverage.

After this result/CSV push, removed532737565 logical bytes across5670 files: both finished RT scratch leaves and pushed prior ready254/rejected-inline verifier/transport bulk. All254 current triples, operational fixed controller, latest full KVM output, actual JIT/export/code, exact source/controls and open mutex refusal remain. Two RT build roots remain. [Inventory](../../archive/experiments/rt-live/resident-refusal-data/retirement.csv).

After the [258-entry successor](ready258-analysis.md) pushed, its [inventory](../../archive/experiments/rt-live/ready258-data/retirement.csv) retires this run's superseded verifier/transport bulk. Actual JIT/export/code and exact inputs remain; the rejected-inline run also retains both original and refused mutex verifier logs. Latest complete KVM output belongs to that successor.
