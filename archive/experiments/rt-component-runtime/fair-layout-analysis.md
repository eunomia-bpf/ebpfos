# Migrating the fair-scheduler component's owned record

The next layout adds one reserved unsigned field to the fair-scheduler
component's owned record. The record grows from 640 to 704 bytes: the retained
runqueue, scheduling entity and observation move by 64 bytes because their
existing alignment is preserved. The original 256-byte Linux `cfs_rq` and
256-byte `sched_entity` layouts and both original Linux function bodies stay
unchanged. This tests private owned storage, not live scheduler runqueues.

The selected pair remains `avg_vruntime` and `vruntime_eligible`, admitted with
complete closures in WK's completed `20261013T221458Z` table, with canonical
BusyBox trace counts 48/13. The newer open-boundary result is pending; no new
WK admission or execution-path coverage number follows. Both selected bodies
have zero native callees. The native oracle independently selects original
Linux IR and runs in a separate KVM guest.

## BTF-generated migration

The C++ generator walks the old/new BTF by member ID, including named fields
whose nested struct type is anonymous. It pairs 65 scalar fields, eight pointer
fields and one four-byte numeric storage block. Each non-NULL pointer must
match a complete compatible contained subobject before any destination store.
The generated C copies scalars and assigns pointers to actual destination
members. The current-entity address moves to the new entity; no integer
address representation is copied as a pointer. The other pointer fields are
NULL in these source workloads. During held requests, all four current-entity
weight patterns are used so every actual migration rebases a non-NULL current
pointer. Ordinary requests retain all eight preceding input patterns.

The unchanged lock representation contains anonymous union alternatives. A
pointer-free numeric union, or its retained enclosing struct, can be copied
as an unchanged storage representation without selecting a union member.
The generator checks every alternative for numeric complete storage and
matches the complete BTF shape before emitting the exact byte copy. A pointer
in any alternative, unsupported extent or tag refuses. Standalone bitfields,
unsized arrays and a root anonymous union without a retained enclosing member
also refuse. Union interiors are not enumerated as addressable pointer
targets. The actual scheduler lock remains zero in KVM; no lock-ownership
transfer protocol is claimed.

Generated C validates every pointer and the reverse reserved-field default
before stores, clears the inactive destination and sets the declared new
field to zero. Reverse migration refuses a nonzero reserved value. The
source/destination roots are disjoint, stable, supplied allocations; escaped
aliases, arbitrary heaps and all scheduler type users are not discovered.
BTF versions in the emitted entry contracts must equal the migration plan.

Host controls execute 160 graph copies, 128 numeric-storage copies and 320
refusals with unchanged destination storage. They cover cycles, aliases,
pointer-to-pointer selectors, NULL/external/one-past/function addresses,
anonymous nested records, named numeric unions and numeric anonymous union
storage with bitfields. Four unsupported layouts refuse. Regenerating the
preceding RCU schema produces byte-identical 61,418-byte C. These are host
diagnostics, separate from the KVM evidence below.

## Quiescence, progress and rollback

The existing compiled C runtime closes both registered entries and drains
the whole two-function request before migration. A request held after the
average update still has its eligibility test to complete; migration, release
and publication refuse while it is in flight. After actual return, one supplied
object is copied and code plus both entry registrations plus layout are
published in one epoch. Both allocations remain resident.

Each trial cancels a completed inactive copy, reopens the old version and
executes another original request, then copies that current state again.
A real entity reference into the other allocation refuses before any target
store. Four reverse trials also reject a nonzero reserved field. Wrong
candidate, stale epoch, wrong object ordinal, incomplete inventory,
duplicate cancellation and code-only layout publication are refused.

A stale predecessor on the second entry registration fails after the first
has changed. Its inverse restores that first entry, keeps the old layout
active and closed, and retains all old source work. Rebuilding the ledger
and copying current state permits retry. The test checks both complete raw
records inside the controller on refusals and source preservation. Output
normalizes only the current-pointer address, while the compiled migration
refreshes its selector by comparison with the actual destination entity.
The supplied runtime entry effects are measured; Linux timer/work/callback
registrations are not discovered here.

## Counterexamples

Raw `results/rt-fair-layout-20261014-01/` contains the focused schema and original
generator: it aborts on the anonymous nested record before KVM. The repair
uses BTF member IDs and supports unchanged pointer-free numeric union storage;
no source layout or pointer is replaced by a simplified representation.

`results/rt-fair-layout-20261014-02/` stops at separate-object linking before
KVM. The logical source types match, but using the storage-only schema as
BTF context for the Linux provider changes the read-only eligibility export's
physical ABI from `(cfs_rq *, u64)` to a scalar argument record. The linker
correctly refuses. Provider lowering now uses canonical callable BTF; owned
entry and manager lowering use the new storage schema. No call is coerced or
prototype check removed. The diagnostic records both actual prototypes.
The generator was finalized during this attempt's tool build; separate final
source snapshots and the subsequent reproducible build retain that distinction. The host-tested tool
compares byte-identical to the final schema build generator.

Final raw `results/rt-fair-layout-20261014-03/` contains the passing layout
pair. Each guest completes 152 requests and 152 calls per original member,
nine loads/publications/closes, 24 migrations, eight held calls, eight
cancellations with old-version progress, eight external-reference refusals,
four reverse-default refusals, eight partial-registration rollbacks and 117
expected refusals, with zero failures. All 118 owner/migration observations
and five complete differential histories match. Fifty-six complete-record
checks per guest verify source preservation or refusal before stores; the
640-byte retained state also matches across copies and separate guests after
normalizing only the current-entity address.

Raw `results/rt-fair-layout-regression-20261014-01/` reruns the preceding
switch-only pair. Its 144-request histories and all five executable objects
match `results/rt-fair-group-20261014-03/` byte for byte in their respective
comparisons. Both layout providers also retain the complete original executable
sections. In total, four passing KVM guests and 32 checks are recorded in
22 adjacent `fair-layout-*.csv` extracts, each at most 854,870 bytes. Raw
compiler tools, source/schema/generated-C snapshots, contracts, verifier and
workload output remain compressed, including both pre-guest failures.

## Measurements

The separate four-vCPU, 1 GiB native/eBPF KVM guests use the retained project
seven-stage compiler, Clang/LLVM 18.1.3 and Linux 7.1.8 #6. The actual P image
`.build/p-busybox-open-20261014/image` hashes to
`2922b6f3174a5d65008254680fb89734b263aea6ae45e0da4f019677cf5c357a`.
The consumed libbpf archive resolves under
`/var/tmp/sc-native-inline-cr4-20261012/image/`, SHA256
`7adc6c16ff9fc6ea886bb960bda9d524f23bf2928dac3ca0e19efc84661838d8`.
Actual tool identities and build commands are retained; no newer P image is
needed because the selected functions have no native imports.

| Measurement, median | Native guest | eBPF guest |
|---|---:|---:|
| Candidate preparation, 8 samples | 38.083 ms | 31.127 ms |
| Final state copy, 8 samples | 1.580 µs | 8.715 µs |
| Successful publication, 8 samples | 2.330 µs | 12.560 µs |
| Final migration epoch through publication, 8 samples | 593.677 µs | 591.048 µs |
| Broad closed-entry interval, 8 samples | 2,984.847 µs | 1,709.257 µs |
| Ordinary two-member request, 128 samples | 1.246 µs | 2.825 µs |

Preparation includes candidate verification. The final epoch starts after old
source progress and includes closing/draining, intentional publication failure,
retry, copying and observations. The broad interval additionally includes held
return, cancellation, refusal controls and resumed old work. Ordinary timings
include entry observations, clocks, scheduling and eBPF test-run transport.
Concurrent workstreams were active. These measurements establish no speed ranking
or isolated zero overhead for real Linux callers. The original providers have
no switching lookup or accounting call.

The layout programs have 564/567 instruction slots and eleven function records.
Their loads process 2,282/2,290 instructions and name six independently checked
readers each. The compiled migration owner processes 11,000; switch-only
regression retains 4,990. All limits remain 1,000,000. BusyBox ftrace records
8,792/9,677 native `avg_vruntime` events in the native/eBPF layout guests.
These show workload reach, not replacement of those live native calls.

## Limits

This migration keeps the original bodies and Linux data types unchanged while
changing their owned container. It does not establish arbitrary scheduler
layout changes, full-context quiescence, all-object/reference discovery,
source effect integration, physical reclamation or live Linux entry binding.
The private executed BusyBox-original inventory remains eleven; live routing
remains zero, and no 80% execution-path share is claimed. No kernel change,
new KOperation/native entry, verifier-budget change or whole-image batch is
introduced.
