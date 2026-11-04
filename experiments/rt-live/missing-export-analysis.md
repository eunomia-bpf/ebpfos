# A missing export must not abort other verified arrivals

**278 functions linked in place together, count unchanged:236 kernel/sched
plus42 across11 other modules;69 canonical BusyBox members/1,012.** No new
eligible name remains in the latest committed SCH handoff. This step repairs
a runtime batch failure: a loaded offer without its requested export must
leave its resident alone while other accepted offers publish. All278 canonical
artifact triples remain identical. [Functions/cost columns](../../archive/experiments/rt-live/missing-export-data/functions.csv),
[modules](../../archive/experiments/rt-live/missing-export-data/modules.csv), [canonical residents](../../archive/experiments/rt-live/missing-export-data/retained-residents.csv).

The controller initializes a cold request to zero. When BTF lookup returns
ENOENT, it correctly skips the resolver call, but then treats descriptor0 as
an uncertain acquired lease and increments the batch error count. That aborts
publication of an independently verified offer in the same completion snapshot.
Only an issued resolver request can acquire such a lease. Restrict that error
check to the existing nonzero export ID; retain all previous handling after
actual requests, including transport/ownership uncertainty. No resolver or
native-callable ABI check is bypassed, no missing export is accepted, and the
bad graph is never installed or invoked as the requested source function.
[Controller](ondemand_switch.cpp).

Raw:`results/rt-missing-export-20261016-01/`. A first four-vCPU/2GB KVM boot
with the frozen preceding controller reproduces the bug. All278 initial source
entries verify and link. A real admitted sched_domains_mutex_lock graph, offered
under the resident sched_domains_mutex_unlock name, independently loads but has
no requested BTF export. It returns ENOENT without any resolver request. A second,
unchanged entity_eligible graph copy verifies and resolves; the controller still
records errors1, applies0 updates, exits1 and restores278. All834 entry checks
pass. Its39 complete BusyBox blocks match the later separate native oracle;
362 partial bytes receive no credit. This is an expected controller failure,
not a failed source differential. [Before](../../archive/experiments/rt-live/missing-export-data/before.csv),
[before workload](../../archive/experiments/rt-live/missing-export-data/before-workload.csv).

Three fresh corrected KVM boots run original native Linux without activation,
normal switching and injected workload failure on the same retained image in
separate boots. Each compiled arm initially admits278, records the missing
export as a rejected offer, accepts and publishes the valid copy through the
same278-entry journal, and restores278. Update attempts2, accepted/applied1,
update-cold refusal1; initial load/cold and controller errors0. The bad resident
and all276 other unaffected targets keep their exact first-generation addresses.
Stale/invalid preparations refuse and leave active text intact; successful
preparation also leaves active text intact before the one slot1→2 switch.
**All4,448 entry-byte checks pass.**
[Arms](../../archive/experiments/rt-live/missing-export-data/arms.csv), [offers](../../archive/experiments/rt-live/missing-export-data/update-admissions.csv),
[controls](../../archive/experiments/rt-live/missing-export-data/controls.csv), [journal](../../archive/experiments/rt-live/missing-export-data/journals.csv),
[entry-check parts](../../archive/experiments/rt-live/missing-export-data/entry-byte-parts.csv).

Native completes two BusyBox blocks; normal38 including two after the final
278-entry publication; forced36 plus404 partial tail bytes. Every complete
body equals separate native output. The partial tail receives no credit.
[Workload](../../archive/experiments/rt-live/missing-export-data/workload.csv). Installed bindings and workload
agreement do not establish individual hits, source-function return/state
comparisons or current per-call cost. All hit/differential/median/tail columns
remain unmeasured, timing samples0; no new timing study or whole-image batch.
The earlier update_deadline writability and two I/O source-ABI refusals remain
unchanged and native, as recorded in [ready278](ready278-analysis.md).

A valid late reload can contain identical source bytes. The code reader now
also follows applied update receipts, independently of its changed-source flag,
and dumps both the first and selected JIT instances. It leaves source-change
and coverage counts at0. All494 decoded before/after/native instructions are
individually listed and annotated: root22/77B in both JIT instances versus
native4/18B; helper189/707B versus32/109B. This fixes observation, not codegen.
[Actual exports](../../archive/experiments/rt-live/missing-export-data/exports.csv), [extents](../../archive/experiments/rt-live/missing-export-data/code-counts.csv),
[each instruction](../../archive/experiments/rt-live/missing-export-data/instruction-attribution.csv).
The complete native yield_task_fair source caller remains in raw code/; it
inlines entity_eligible. There are zero aligned direct root callers or observed
stack claims. [Caller relation](../../archive/experiments/rt-live/missing-export-data/source-callers.csv).

The host controller condition runs only during cold linking. Ordinary calls
retain the existing one5-byte native-entry JMP and direct JIT body, with no
new manager/program-run wrapper, lock, atomic, lookup, ticket, counter or version
check. Existing frame, probe-read/nullability checks, spills and wide arithmetic
remain. No call-cost reduction or few-nanosecond claim follows from this fix.
The manager C source and1,272 executable syscall bytes are unchanged; complete
ELFs differ in frozen source-path debug metadata. The first post-build whole-ELF
equality assertion was an invalid comparison and is retained as a host readback
diagnostic, not a compiler failure. The first fixture name was absent from the
manifest and stopped host setup before guests; the corrected fixture uses an
actual retained void(void) graph. [Manager](../../archive/experiments/rt-live/missing-export-data/manager.csv),
[diagnostics](../../archive/experiments/rt-live/missing-export-data/setup-diagnostics.csv).

The actual execution image stays
`results/rt-rebind-20261016-01/execution-image/`: frozen Linux7.1.8 build6 native
aggregate with1edf428f2 entry preparation, LLVM18.1.3/BPFv4 source emission and
BPFv3 cold manager. Its historical2048 subprogram cap is unchanged, not pristine
upstream256 evidence. Concurrent kernel/compiler work is excluded from the
frozen run. No kernel, verifier, JIT, budget, source-body contract, native
registration or KOperation change occurs. Native boot runs ordinary original
Linux bodies separately with activation off.

Runqueue/task layouts and state stay in place. Stock ftrace batch text writes
precede the stop-machine publication point; not all writes occur stopped.
Published old graphs stay retained for suspended frames. Full stack drain,
physical reclamation, effect undo and layout migration remain open. Immutable
compiled internal calls retain their bindings until callers are re-emitted.

Canonical manifest:`results/rt-missing-export-20261016-01/current-functions.json.gz`
reuses all278 preceding artifact triples byte-for-byte. The actual independently
loaded copy and its selected target are recorded separately in guest selected/
export receipts, with its identical source triple in inputs.zip. Exact before/
after runtime sources, binaries, snapshots and control/recipe sources are frozen
there. Promoted controller/manager use
`.build/rt-whole-scheduler-20261016-01/arrivals/missing-export/`; no active run
will need finished scratch after publication. Before/final full KVM outputs
and failure controls remain. Cleanup follows pushed analysis/extracts and a
complete deletion inventory; two RT roots remain.

After featuree0d2a2b83 and its extracts were pushed, retired finished missing-
export scratch:2,320 files/346,019,729 logical bytes, plus prior ready279 main-arm
superseded verifier/transport bulk:1,116 files/7,699,559 logical bytes. The
[inventory summary](../../archive/experiments/rt-live/missing-export-data/retirement.csv) totals3,436 files/
353,719,288 logical bytes; complete per-file inventory preceded deletion.
All278 canonical triples, promoted corrected controller/manager, actual image,
source/control archives and this run's complete before/after KVM outputs remain.
The prior update_deadline negative verifier logs are explicitly excluded from
pruning. Two RT build roots remain; no execution, count or cost result changes.

After the successor [279-entry intake](admitted279-analysis.md) and extracts
were pushed as `5cabd7e14`, removed this run's superseded main-arm positive
verifier/transport bulk:1,114 files/7,682,574 logical bytes. Complete pre-deletion
inventory and [extract](../../archive/experiments/rt-live/admitted279-data/retirement.csv) are retained with the
successor. Before-bug KVM, missing-export and accepted-reload arrival controls,
selected JIT/code, entry journals, canonical artifacts and exact source archives
remain. No result changes.
