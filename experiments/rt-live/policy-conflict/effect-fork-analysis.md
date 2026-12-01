# A copied effect journal must not undo its parent's shared object

The [cold task-view helper](../task_view_effects.h) now binds each active effect
trial to its creating task. An ordinary fork child's copied journal returns
EXDEV before invoking an inverse or selecting a view. Parent recovery remains
valid. The creator must remain alive and callers must stay in its PID namespace:
this is cooperative active-journal ownership,not durable task identity or an
ownership-transfer protocol. Ordinary component calls never consult this field.
[Controller](rollback.cpp), [regression](../../../archive/experiments/rt-live/policy-conflict/effect-fork-data/regression.csv).

The preceding pushed header fails seven actual KVM subject checks. A parent
moves a shared open-file offset8192→12288,then forks between trial begin and
finish. Its duplicate descriptor and the child's inherited descriptors alias
the same actual Linux open-file description. The child successfully runs the
copied inverse,leaving8192;the parent then runs its own inverse,leaving4096
instead of8192. A separate child also commits a copied active journal. Private
copies of bookkeeping do not give independent ownership of this shared effect.
The old-header boot exits1 with one parent summary error;all seven raw failures
are retained. The unchanged regression controller with the fixed header records
EXDEV,child inverse count0,parent inverse count1,and restored8192.
[Old failures](../../../archive/experiments/rt-live/policy-conflict/effect-fork-data/preceding-failures.csv),
[header-only comparison](../../../archive/experiments/rt-live/policy-conflict/effect-fork-data/source-comparison.csv).

Three final KVM boots pass **584 checks**,including **114 common observations
equal to native**,24 probe-free graph-lifetime checks and14 required control/peer
overlaps. Both child attempts preserve the parent's two code descriptors.
Native performs the parent cursor operations directly;its child reports without
running an inverse. The compiled negative actively attempts both child rollback
and commit. Two process groups retain their SQLite connections and mappings of
the same immutable67,268,608-byte database. Each lookup task completes176 planned
requests;the peer completes23 native,42 observed and40 probe-free scans,with
fresh progress inside every phase. Observed compiled entry calls total173:
128 planned lookup,two lost-begin probes,one recovered-close probe and42 peer
calls. Database hashes stay unchanged in all four boots,including the failed
preceding-header run. [Summary](../../../archive/experiments/rt-live/policy-conflict/effect-fork-data/summary.csv),
[checks](../../../archive/experiments/rt-live/policy-conflict/effect-fork-data/checks.csv), [phases](../../../archive/experiments/rt-live/policy-conflict/effect-fork-data/phases.csv),
[routing](../../../archive/experiments/rt-live/policy-conflict/effect-fork-data/routing.csv), [overlap](../../../archive/experiments/rt-live/policy-conflict/effect-fork-data/switch-overlap.csv).

All previous partial-apply,partial-inverse,failed-selector and lost-reply cases
pass again. The probe-free guest installs no observers. Its24 graph checks
retain the previous backup-only old-graph lifetime/retirement scope;all four
loaded graph instances across the final compiled guests retire. Fork children
are explicitly reaped before the parent continues;their inherited references
end through normal kernel cleanup. This is not a new exclusive-child-lease or
queued-callback proof. [Effects](../../../archive/experiments/rt-live/policy-conflict/effect-fork-data/effects.csv),
[leases](../../../archive/experiments/rt-live/policy-conflict/effect-fork-data/leases.csv), [release](../../../archive/experiments/rt-live/policy-conflict/effect-fork-data/released.csv).

The new task_id occupies offset36 of the existing40-byte LP64 cold record's
trailing padding;the base view owner stays20 bytes. These sizes are a host ABI
diagnostic. Previous-format active records are not migrated:clients must drain
them before upgrading the bootstrap record. A late comment makes the live-task
and PID-namespace preconditions explicit;rebuilding produces a byte-identical
entire controller. Both exact executed and clarified headers are archived.
Public C/C++ clients pass. No kernel data layout,compiler,verifier,JIT,budget or
KOperation changes. Both mapping-policy objects,authority,manager,observer,
SQLite3.45.1 library and database remain identical to the usefulness confirmation.
[Layouts](../../../archive/experiments/rt-live/policy-conflict/effect-fork-data/owner-layout.csv), [clients](../../../archive/experiments/rt-live/policy-conflict/effect-fork-data/client-syntax.csv),
[unchanged inputs](../../../archive/experiments/rt-live/policy-conflict/effect-fork-data/unchanged-inputs.csv),
[archives](../../../archive/experiments/rt-live/policy-conflict/effect-fork-data/archives.csv).

The [obligation table](../../../archive/experiments/rt-live/policy-conflict/effect-fork-data/obligations.csv) distinguishes this
checked ownership failure from caller requirements. Parent/child effect actions
are serialized;arbitrary concurrent writers,two different stateful algorithms,
PID-namespace transitions,creator death,workers/IRQ and live layout migration
remain unestablished. General PoCs5/6 remain unaccepted with their earlier
closed timebox unchanged. This safety fix adds zero linked names;the separate
[headline readback](../../../archive/experiments/rt-live/policy-conflict/effect-fork-data/linked-headline.csv) is a union of scoped
cohorts,not one joint residency interval. RT's joint cohort remains2,517;
existing task-table/indirect dispatch remains and total per-call cost is
unisolated. No new timing study or whole-image compiler/admission batch ran.
Usefulness2 retains its previous5.58%/6.35% scope.

Native is a separate boot of the same L1-enabled Linux7.1.8 image,not a separately
built stock kernel. Raw:`results/rt-policy-effect-fork-20261018-01/`,at
`kvm/{preceding-header,native-final,observed-final,lease-final}`.
Exact source/guest closures,controllers,commands and all observations are in
`inputs.zip`,`outputs.zip` and`preceding-replay.zip`. Expanded owned duplicates
retire after this evidence is pushed;canonical inputs and two RT build roots
remain. No operator or workstream was awaited.

After `15a5ec80a` was pushed,[retirement](../../../archive/experiments/rt-live/policy-conflict/effect-fork-data/retirement.csv) removed 259 completed raw/build files/122,191,872 allocated bytes. Inventory and retained hashes were persisted before deletion. No live reader or foreign path was removed;all12 retained canonical/archive/image paths stay hash-identical and all six replay ZIPs pass CRC. Expanded raw citations above are historical;exact replay archives and two RT build roots remain.
