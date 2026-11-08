# Select a registered target and reserve its execution together

A queued entry sampled the old export, then acquired execution permission in
the new version after a layout switch. Both separate native/eBPF KVM guests
reproduce that sequence on the chosen `pcpu_block_update` component. The old
program remains loaded, so it can actually run: its two original Linux calls
change the inactive 32-byte object while the published 40-byte object remains
unchanged. The inventory incorrectly names the new code version. This extends
the [entry-state sampling prototype](../../../experiments/proto/archive/runtime/entry-state-order/README.md) to an
actual registered target, loaded descriptors and BTF-generated migration.

## Product boundary operation

[registered_entry.c](../../runtime/link/compiled/registered_entry.c) adds
`ebpfos_execution_begin_registered`. At a scheduling/entry boundary it claims
the existing inventory writer, rechecks closed admission, selects the current
registration cell, checks its owner/incarnation against the published binding,
and reserves pending execution for that owner. It retains target and registration
identity before releasing the writer. These stores and the pending reservation
are one operation. Closed admission, a mismatched registration or an occupied
slot refuses without changing the execution record or selection output. Slot
and kind are retained scalar inputs; checked indices are not reloaded after a
mutable diagnostic call.

The caller retains the returned execution ticket and selected metadata through
actual source return, then completes the slot through the existing execution
API. All such slots belong to the publication/removal drain. The associated
registry contains the already admitted, typed targets whose program references
the component owner retains. A scalar target handle grants no executable
or field-write authority. The inventory, registry and records have stable,
disjoint storage supplied by their owner. This operation discovers no queues,
objects or aliases and preserves no timer deadline. An input that has already
captured an old object/layout must retain that version or drain; this test's
parked input contains only layout-independent integers.

Product policy is C compiled by the project's own pipeline into verified eBPF.
The diagnostic C++ caller maps the checked target handle to the actual retained
program descriptor and observes results. The old/new objects each contain the
original allocator group as subprograms and one entry that calls the original
algorithm twice. Calls inside that entry remain direct. Neither the original
Linux body nor ordinary source calls consult the new registry/record. This is
a boundary operation, not a per-call switching lookup.

The hook holds before any target read in the product path, and after sampling
in `registered_entry_legacy.c`, which is diagnostic only. It uses stock
`bpf_loop` with a bounded stop check; production omits the hook and separate
hold map. Neither code nor state is reclaimed in the negative. No native
coexistence route, KOperation, verifier extension or compiler rule is added.

## Separate KVM evidence

[Negative pair](../../results/rt-registered-entry-unsafe-20261013-02/) samples
target 1 / registration 1, holds before reservation, and allows the original
held source call to finish. The runtime then migrates 32 to 40 bytes and
publishes binding 2. Releasing the sampled entry reserves code version 2 but
retains target 1 and the old registration. Actual old code changes the old
object while the new object remains byte-identical. Both controllers return
expected diagnostic status 12; the stopped workloads return 143; four actual
original source phases have completed. [Five complete records](registered-entry-counterexample.csv)
retain both layouts, registry, execution and target metadata.

[Final primary pair](../../results/rt-registered-entry-20261013-03/) holds eight
entry attempts before they acquire any target. Every resumed attempt selects
the newly published target and matching registration and reserves that version.
Duplicate entry refuses and preserves the reservation/selection. A ticket from
the preceding trial cannot enter the new reservation. With the entry still
pending, the runtime closes admission: fresh registered arrival defers, the
current drain reports its pending holder, and current removal refuses before
changing the ledger or closing the actual descriptor. The already reserved
entry executes while admission stays closed. Only after its actual return does
its execution slot clear; reopening retains the same registration. Old code
then retires through the existing complete scan/removal path.

| Final evidence, per guest | Primary / journal regression |
| --- | --- |
| Delayed registered entries / original Linux calls | 8 / 288 each |
| Closed / duplicate / stale-ticket refusals | 16 / 8 / 7 each |
| Current-drain / current-removal refusals | 8 / 8 each |
| Successful loads / publications / descriptor closes | 9 / 8 / 9 each |
| Copy cancellations / unsupported reverse-layout refusals | 8 / 4 each |
| Partial publication rollbacks / inverse refusals | 8 / 1 each |
| Stale migration commands | 32 / 32 |
| Failures | 0 / 0 |

[Combined journal-retention pair](../../results/rt-registered-entry-retention-20261013-02/)
also holds eight abort retentions and eight publication retentions, with all
64 competing-command refusals preserving the transaction, journal and layouts.
It completes the same 288 source calls and registered-entry checks. The earlier
[primary pair 02](../../results/rt-registered-entry-20261013-02/) and
[combined pair 01](../../results/rt-registered-entry-retention-20261013-01/)
already passed target selection, duplicate/stale ownership and current-drain
checks; the final pairs additionally test closed admission and actual descriptor
removal while a registered entry has not executed yet. Their original passing
streams are retained separately, not replaced by the stronger tests.

All [42 complete differential streams](registered-entry-differential.csv)
match without projection: 22 final/negative streams plus 20 retained earlier
streams. [Results](registered-entry-results.csv),
[206 final entry records](registered-entry-entries.csv),
[96 combined journal records](registered-entry-retention.csv),
[migration storage](registered-entry-migrations.csv),
[effect storage](registered-entry-effects.csv),
[execution policy](registered-entry-policy.csv),
[actual held source entries](registered-entry-inflight.csv),
[source states](registered-entry-cases.csv) and
[program metadata](registered-entry-programs.csv) retain key data. Complete
padding/reserved journal records are included. Numeric descriptors/program IDs
are separately observed, and every successful close is checked with EBADF.

[Host attempt](../../results/rt-registered-entry-unsafe-20261013-01/) stopped on
two unused C++ variables in the negative branch; no guest ran.
[First fixed attempt](../../results/rt-registered-entry-20261013-01/) completed
native KVM with status 13 / workload 0; compiled KVM was not launched. Its
current-version blocking scan changed the later old-retirement error from the
expected stale result to busy. The repaired observer obtains a fresh old scan
after the registered entry returns. One bounded diagnostic source hold also
expired in trial 5, returning `-ETIMEDOUT` before its second original call.
The raw driver reports 288 nominal source calls, but phase tags establish only
287 actual source phases. The observer now counts those tags, and diagnostic
hold polling has the existing 128-read delay in both oracle and BPF fixtures.
This affects diagnostic scheduling, not Linux work completion or verifier
budgets. The fresh final guests have every phase and zero timeouts.
[Attempt CSV](registered-entry-attempts.csv) keeps those failures explicit.

An extraction started before the combined runner completed output collection
reported a cases-stream mismatch. After the owned runner finished, both its
comparison and extraction pass on the complete files; no guest was repeated
for that report stop. Its early error and report diagnostic are compressed in
the combined raw root.

## Admission and measurements

The fixed L1 image is read in place from
`.build/p-native-source-prototypes-20261013/image`: Linux 7.1.8 #6 SMP PREEMPT,
clang/LLD 18.1.3, four CPUs / 1 GiB, image SHA256
`533673dfcfd09222788d78df9a89c26be907a3f54cdc4035ebb87675d705c784`.
The frozen compiler is restored from the prior runtime record; libbpf is the
existing `.build/sc-fixed-memory/source/tools/lib/bpf/libbpf.a`.
[Context](registered-entry-context.csv) and
[admission](registered-entry-verifier.csv) retain actual identities. Final
manager work is 9,162 instructions; the combined manager is 12,456; the
negative manager is 9,116. The unchanged work limit is 1,000,000. With the longer
diagnostic polling, source entry roots process 901/1,013 instructions; the
negative's older diagnostic roots process 645/757. All have four functions and
stack depths `24+0+0+0`. These changed entry-root counts are diagnostic hold
code, not changes to the original Linux algorithm.
[Provider byte comparison](registered-entry-providers.csv) confirms that both
selected old/new provider objects equal the earlier allocator run byte for byte.

[Primary timings](registered-entry-timings.csv), native/compiled medians:
load 2.376/2.023 ms; publication 0.615/4.701 us; closed-to-publication window
255.750/326.023 us; retirement 70.606/71.500 us. Registered wait-to-admission is
4.850/3.288 ms, including the deliberately held entry, old-call completion,
loading, migration controls and observations. The later current-admission
closure is a separate queue-removal test after publication. Combined publication
medians are 376.894/421.594 us because it deliberately holds journal retention
and runs competing commands. These intervals establish no production wait bound.
[Ordinary intervals](registered-entry-ordinary.csv), 128 per guest, have primary
medians 3.140/11.483 us; combined medians 3.815/14.910 us. They include manager
invocations, observation/transport and two source calls. No bare-call overhead
or causal speedup is inferred from these shared-host measurements.

The simultaneous acknowledged BusyBox mount/copy/comparison workload runs Linux
separately from the private tested component; [filtered traces](registered-entry-trace.csv)
retain its real kernel calls. The selected Linux component performs no source
callback/timer registration here: the registry contains its runtime-published
exports. This step handles admission from those exports; it does not lower
Linux timer/work registration idioms or discover their queued payloads/rearm
producers. No BusyBox-path function is newly admitted, and live replacement
share remains zero. Whole-image boot, general caller/context and object-holder
closure, source registrations and physical reclamation remain open. No whole-image
batch ran. Raw outputs are compressed under all seven cited roots; no canonical
IR, BTF or image was copied.
