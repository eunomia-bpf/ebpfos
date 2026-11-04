# Pairing a task-view rollback with an effect inverse

The new [cold helper](../task_view_effects.h) composes the existing task-view
journal with an explicit application/inverse callback pair. It arms the inverse
before apply, retains both code leases after partial failure, and undoes effects
before restoring the previous selection. A completed inverse is retained across
a selection-transport failure and is not repeated on retry. Any failed apply or
attempted rollback closes commit until recovery finishes. A successful commit
keeps the effects and releases the previous graph. The caller supplies effect
semantics, serialization, affected-object quiescence and callback/argument
lifetimes; this is native bootstrap code, not inferred or durable transactions.
[Controller](rollback.cpp), [checked cases](../../../archive/experiments/rt-live/policy-conflict/effects-data/checks.csv).

Three final KVM boots pass **502 checks**, with **96 common observations equal
to the separately booted native oracle**, 24 probe-free graph-lifetime checks
and 14 required switch/peer overlaps. Each lookup process completes 176 planned
SQLite requests while its separate process group peer scans the same immutable
67,268,608-byte database inode/page cache. The peers complete 23 native, 48
observed and 39 probe-free scans, with fresh progress in every phase. Database
hashes are unchanged. The traced run records 128 planned compiled lookup calls,
two lost-begin probes, one recovered-close probe and 48 peer calls: **179 actual
compiled entry calls**. The probe-free run attaches no entry observers and all
four loaded graph instances across the two compiled boots eventually retire.
[Summary](../../../archive/experiments/rt-live/policy-conflict/effects-data/summary.csv), [routing](../../../archive/experiments/rt-live/policy-conflict/effects-data/routing.csv),
[leases](../../../archive/experiments/rt-live/policy-conflict/effects-data/leases.csv), [release](../../../archive/experiments/rt-live/policy-conflict/effects-data/released.csv),
[overlap](../../../archive/experiments/rt-live/policy-conflict/effects-data/switch-overlap.csv).

The new effects operate on two actual three-page MAP_SHARED mappings of that
same file in the lookup task. Protecting their middle pages with PROT_NONE
splits the VMA graph. Their users remain quiescent during the trial; the peer
uses its own mappings. The inverse restores the first alias, then a deliberately
misaligned second mprotect returns EINVAL. The first page is readable and the
second remains protected. Both code descriptors stay live and commit refuses
EOWNERDEAD. Healthy inverse retry resumes at the second alias; a frozen request
map then refuses code restoration with EPERM. A later healthy selector retry
restores the old version without calling either inverse step again. The actual
attempt ledger records one first-alias inverse and two second-alias attempts.
This is real syscall failure with a deliberately invalid controller argument,
not an organically occurring allocation failure. [Effect attempts](../../../archive/experiments/rt-live/policy-conflict/effects-data/effects.csv),
[phase state](../../../archive/experiments/rt-live/policy-conflict/effects-data/phases.csv).

A second case fails apply after only the first alias changed. Commit refuses;
undo restores that completed prefix and never touches the unapplied second
step. A successful subsequent trial commits with both protections intact;
a separate, explicit later operation restores them. A lost selection reply
executes neither apply nor inverse, but retains the code journal for recovery.
All earlier failed-close/failed-reply cases pass again. The inverse owns its
resumable cursor: the generic helper does not infer which writes a callback
completed or replay syscalls from their return values.

Both policy objects, authority, manager, observer, SQLite 3.45.1 library and
input database remain byte-identical to the usefulness confirmation. Clang18.1.3
builds the controller; public C and C++ header clients pass. Final boots use one
frozen controller and the same L1-enabled Linux7.1.8 image, with native selection
and no compiled views in the separate oracle boot. This is not a separately
built stock-kernel comparison. An earlier native-only controller pilot passed;
its exact differing source/binary/output is retained separately and excluded
from the final three-boot counts. Initial launch lacked the reconstructed Python
guest helper and stopped before KVM; restoring that unchanged helper fixed
launch. [Inputs](../../../archive/experiments/rt-live/policy-conflict/effects-data/unchanged-inputs.csv), [image](../../../archive/experiments/rt-live/policy-conflict/effects-data/images.csv),
[syntax](../../../archive/experiments/rt-live/policy-conflict/effects-data/client-syntax.csv), [archives](../../../archive/experiments/rt-live/policy-conflict/effects-data/archives.csv).

The [obligation table](../../../archive/experiments/rt-live/policy-conflict/effects-data/obligations.csv) distinguishes checks from
caller requirements. This bounded inverse modifies VMA protections, not Linux
structure layouts; it does not establish arbitrary state migration, queued
callbacks, workers/IRQ compatibility, process-death recovery or two different
stateful algorithms. Restoring code does not undo MAP_POPULATE/page-cache
population or arbitrary SQLite/application effects. General acceptance PoCs5/6
remain unaccepted with their earlier closed timebox unchanged. This step adds
zero linked names; [headline readback](../../../archive/experiments/rt-live/policy-conflict/effects-data/linked-headline.csv) is a
historical named union, not joint residency. Existing task-table/indirect
entry dispatch remains; this cold helper adds no ordinary call-path operations.
No new timing study, cost claim, kernel/compiler/verifier/JIT/budget change,
KOperation or whole-image batch occurred. Usefulness gains retain their earlier
5.58%/6.35% scope.

Raw: `results/rt-policy-effects-20261017-01/`, with final boots at
`kvm/{native-confirm,observed-final,lease-final}`. The directory's historical
naming date differs from its declared/frozen UTC records on 2026-10-18.
`inputs.zip` retains the exact source closure, guest inputs and run/reader
recipes; `outputs.zip` retains all raw observations and commands; `pilot.zip`
retains the excluded native pilot. Expanded duplicates retire after push;
canonical objects and the two reusable RT roots remain.

After `25a0b4af7` was pushed, [retirement](../../../archive/experiments/rt-live/policy-conflict/effects-data/retirement.csv) removed 200 completed raw/build files (117,293,056 allocated bytes). Inventory and retained hashes were saved before deletion. No active readers or foreign files were removed; all 12 retained paths, including six CRC-checked archives, canonical component artifacts and both image files, remain identical. Expanded raw citations above are historical; complete replay archives remain and there are two RT build roots.
