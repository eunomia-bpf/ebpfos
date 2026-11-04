# Link scheduler and BusyBox cohorts without conflating entry sites, 2026-10-15/16

**Verified functions active together remain135. New active entries:0.**
The199/198-entry plans below failed whole-component loads and receive no
activation, differential or timing credit. This is a preparation/failure step;
[the preceding measured group](timing-context-analysis.md) remains the execution
baseline. Raw: `results/rt-scheduler-busybox-union-20261015-13/`, including the
initial premature component start, source binding logs, all component attempts,
`paired/`, `context-preflight/`, and the three final host-control groups.

`cohort_inputs.py` takes retained WK manifests/ZIPs, their source BTFs and
prepared/terminal authority tables. Existing C++ image/field tools rebind the
source units and authority into the actual execution image before ordinary
static linking. It contains no function names, argument lists or IR rewrites.
The first cohort owns overlapping names; all11 duplicates remain reported.
WK scheduler `20261015T205136Z/sched` supplies234 retained inputs; BusyBox
`20261015T200434Z` supplies118 admitted roots/support inputs. All341 distinct
units rebind, with1355 source authority rows. Source compilers differ (scheduler
4f73cbf6b1135acb4080d48af429e85016839114; BusyBox6aeb17076128798f294601d03cee9b82c70c4ea1),
so this is a composed cohort, not an isolated compiler delta. The native image
and original source caller code are unchanged from the135-entry baseline.
[Requests](../../archive/experiments/rt-live/union-preparation-data/requests.csv), [duplicates](../../archive/experiments/rt-live/union-preparation-data/duplicate-roots.csv),
[counts](../../archive/experiments/rt-live/union-preparation-data/counts.csv), [execution-image identity](../../archive/experiments/rt-live/union-preparation-data/identity.csv).

The first static pipeline emitted190 originals/180 candidate entries. Its
entry-site filter also propagated missing trace sites through compiled call
dependencies, losing seven previously bound scheduler entries. A compiled
callee can still execute by an ordinary direct internal call when its native
entry has no trace site. The generic pipeline now keeps those bodies and lets
the final plan report their unbound entries; register-ABI, physical-call and
missing-body checks remain. It emits238 originals and199 candidate entries,
including all135 previous bindings. This recovers a preparation regression;
it is not new execution. [Every site-closure control](../../archive/experiments/rt-live/union-preparation-data/site-closure-controls.csv).

KVM then rejects all four source loads before checking a body: BTF34007 names
the existing per-CPU store8 primitive, but its registration filter excludes
this tracing-component context. BTF symbol/prototype availability alone did
not establish instruction availability. No new KOperation or allowed context
is added. Both actual controllers exit5, with no group open/publication.

`component.py --entry-load-refusal VERIFIER_LOG` passes whole-load stock
refusals to the C++ library audit. It reports callers of unavailable instruction
IDs, or an actual fixed-memory typed-write call rejection, and propagates
those dependency refusals. It changes no remaining instruction, guard, call
contract, field permission, verifier semantics or budget, and creates no native
fallback. These are diagnostic inputs, not function-specific configuration.
The instruction refusal removes one original, leaving237 originals/198 entry
candidates; its two KVM loads advance to1098 processed instructions, then
reject a different contract:

`arg#0 fixed memory cannot erase typed write authority`

`__cond_resched_lock` forwards a trusted kernel spinlock to compiled
`_raw_spin_unlock`, whose fixed-memory writer contract cannot consume that
actual typed object. U's real global/per-CPU lowering remains enabled; this
failure is a compiled formal/caller contract, not a private global map.
**U/P handoff:** retain the real typed incoming object and its source write
contract when composing scalar-only writer formals. Do not relax the stock
typed-write check or substitute anonymous memory. Both loads bind1337 actual
writer records before checking; no source body runs and no journal publishes.
[Every failed load](../../archive/experiments/rt-live/union-preparation-data/load-refusals.csv).

The revised audit replays both refusal classes against the real linked
libraries: ordinary and unrelated-ID controls remain accepted, actual refusals
report exactly one direct failing body each, and IR/call graphs stay unchanged.
All nine earlier physical-ABI and dispatch controls also pass:15 host controls
total. [Controls](../../archive/experiments/rt-live/union-preparation-data/controls.csv). These are diagnostics,
not additional admission, execution or function differentials. The following
runtime step must measure the largest remaining set under BusyBox and keep
these prior failures and any binding losses visible.

The framework still uses existing direct entry jumps and one cold journal.
All earlier limits remain: stock text synchronization followed by a CPU
rendezvous is not an all-CPU-stopped text transaction or old-frame retirement;
rollback restores bindings, not completed source effects. Prior TSC-backed
body spans start after the binding jump and do not establish full-call cost.

Operator checkpoint, 2026-10-16: the195-entry candidate's two cold loads
reach3357 processed instructions and reject the same typed-write class in
`_raw_spin_unlock_irqrestore`, reached from `completion_done`. No entries
publish. The new `entry_build.py`/`entry_prepare.py` orchestrate whole-library
rebuilds, capacity-derived generic tooling and cold group preparation from
actual refusal logs. Syntax checks pass; their first automatic attempt was
interrupted during component preparation, before any KVM phase or ready
receipt. They are checkpointed work, not a verified automatic activation.
[Checkpoint rows](../../archive/experiments/rt-live/union-preparation-data/checkpoint.csv). The operator redirected
RT to machine-code inspection and fixes, with no new timing studies.

Cleanup: removed six superseded, cited/pushed build directories after52b8e5c52
(2397511680 allocated bytes); active inputs and all raw evidence remain.
[Exact paths](../../archive/experiments/rt-live/union-preparation-data/cleanup.csv).
