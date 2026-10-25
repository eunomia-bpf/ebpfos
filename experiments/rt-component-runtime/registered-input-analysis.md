# Claim an accepted input and its registered execution together

The registered-entry interface selects a target and reserves execution, but an
accepted input needs its own ownership too. Separate reservation and input claim
return different inventory tickets. They therefore cannot be completed through
the existing bound-completion interface, which correctly requires one ticket
for both. This step adds that combined boundary operation on the chosen Linux
`pcpu_block_update` component, with actual independently loaded old/new programs,
generated 32-to-40-byte migration, rollback and post-drain source state.

## Product operation and the separate-ticket control

[registered_arrival.c](../../runtime/link/compiled/registered_arrival.c) adds
`ebpfos_arrival_begin_registered`. It receives the existing program-effect
domain, execution slot, registry, accepted-input record and a private caller
descriptor: five BPF arguments. The descriptor retains the acceptance saved at
input acceptance, the requested entry slot/kind, and selected-target outputs.
No stored-pointer descriptor or extra writer is introduced.

Under the existing inventory writer, the function rechecks closed admission,
validates the exact waiting input, selects the current typed registration and
reserves pending execution. It stores the input claimant and selected target/
registration before releasing exclusion. The positive return is both claimant
and execution ticket. Refusal preserves input, execution and selection output.
The shared current-registration selector now lives in
[registered_entry_writer.h](../../runtime/link/compiled/registered_entry_writer.h);
the existing registered-entry API uses that same rule.

A caller carries the positive ticket and private selected metadata through actual
source return, then uses `arrival_complete_bound`. Before source execution it
may return the input to waiting through `arrival_defer_bound`, relinquishing its
selection and later acquiring a fresh one. Existing accepted arguments and
operation identity survive that handback. An executing input cannot defer.
Binding, registry, records and complete target references must have one stable
inventory association and disjoint live storage. This operation enumerates no
Linux queues, aliases or producers and grants no executable or write authority
from scalar handles. Ordinary Linux source calls remain direct and contain no
input, registry or switching operation.

[Separate-ticket KVM control](../../results/rt-registered-input-unsafe-20261013-02/)
uses the existing primitives in their documented order: registered execution
reservation, then unbound input claim. It holds before either operation while
the allocator migrates and publishes its new layout. After release, the
accepted input has claimant 25 while pending execution has ticket 23; its
acceptance remains 7. The selected target is the current published version.
Two actual current-version source calls complete, following the two held old
source calls. Bound completion returns `-ESTALE`, preserving the claimed input
and executing holder. Both separate guests reproduce this and return diagnostic
status 12 / stopped workload 143, with four source phases and zero control
failures. [Six complete input records](registered-input-counterexample.csv)
retain the sequence.

Neither primitive is wrong: their separate tickets are valid, and bound
completion correctly refuses their pairing. A caller retaining separate tokens
would need a separate completion protocol. The diagnostic
`registered_arrival_legacy.c` deliberately tries this incompatible pairing; it
is no product fallback. The new API supplies the atomic pair required by the
product's bound completion and deferral paths.

## Separate KVM results

[Final primary](../../results/rt-registered-input-20261013-02/) accepts one scalar
operation per trial while old source execution remains held. The input remains
waiting, byte-identical, through closed admission, actual object copying,
cancellation, partial registration rollback and successful layout publication.
The resumed boundary selects the current registered target and claims that
same input with the same ticket as pending execution. A duplicate dispatch
preserves the complete input/slot and its caller-supplied output descriptor;
stale acceptance cannot take the new input.

Pending registered execution prevents current drain, registration inverse and
actual program-descriptor close. While admission is closed, the owner returns
that unexecuted input to waiting. Arguments, operation and acceptance stay intact;
claimant and execution holder clear, and the owner relinquishes its selected
metadata. A delayed old entry cannot start source code. The same scalar input
is redispatched after reopening the unchanged graph, with a larger ticket and
fresh selected target/registration. An old completion cannot finish that new
pair. After source execution starts, deferral refuses. Actual source return
precedes bound completion of both input and execution, and duplicate finish
cannot repeat the effect.

| Final evidence, per guest | Primary / journal-retention pair |
| --- | --- |
| Inputs accepted / deferred / completed | 8 / 8 / 8 each |
| Registered source operations / original Linux calls | 8 / 288 each |
| Input ownership and retry refusals | 47 / 47 |
| Closed-entry / duplicate-dispatch / stale-execution refusals | 24 / 8 / 7 each |
| Current-drain / actual current-removal refusals | 8 / 8 each |
| Successful program loads / publications / closes | 9 / 8 / 9 each |
| Copy cancellations / unsupported inverse refusals | 8 / 4 each |
| Registration-publication rollbacks / removal-inverse refusals | 8 / 1 each |
| Failures | 0 / 0 |

[Combined journal-retention pair](../../results/rt-registered-input-retention-20261013-02/)
also passes eight held abort retentions, eight held publication retentions and
64 competing-command refusals. Its inputs remain waiting through those held
commands and preserve their complete bytes. The
[existing registered-entry regression](../../results/rt-registered-input-entry-regression-20261013-01/)
passes 288 source calls, eight delayed entries and all existing refusal/removal
checks after the shared selector change, without the new input interface.

Earlier [primary 01](../../results/rt-registered-input-20261013-01/) and
[combined 01](../../results/rt-registered-input-retention-20261013-01/) already
pass eight accepted/completed inputs, 288 calls and 15 input refusals per guest.
The final pairs additionally test handback, fresh selection, stale relinquished
owners and refusal to defer executing source work. The initial passing streams
remain separate. [Host attempt](../../results/rt-registered-input-unsafe-20261013-01/)
stops on an unused previous-acceptance variable and a C++ signed/unsigned ticket
comparison; it runs no guest. Corrected C++ modes also pass syntax diagnostics
before the fresh KVM builds. [Attempt CSV](registered-input-attempts.csv) retains
that preparation failure.

All [60 complete differential streams](registered-input-differential.csv) match
without projection: 24 final streams, three separate-ticket streams, nine
registered-entry regression streams and 24 earlier passing streams.
[Results](registered-input-results.csv),
[286 final input records](registered-input-inputs.csv),
[206 final entry records](registered-input-entries.csv),
[96 combined journal records](registered-input-retention.csv),
[migration storage](registered-input-migrations.csv),
[effect storage](registered-input-effects.csv),
[execution policy](registered-input-policy.csv),
[held source entries](registered-input-inflight.csv),
[source states](registered-input-cases.csv) and
[actual program metadata](registered-input-programs.csv) preserve key data.
Complete initialized padding and reserved journal records are included. Numeric
descriptors/program IDs are observed separately; successful closes yield EBADF.
Every source-call count is checked against its actual before/after phase tags.

## Admission, timing and scope

The L1 image is read in place from
`.build/p-native-source-prototypes-20261013/image`: Linux 7.1.8 #6 SMP PREEMPT,
clang/LLD 18.1.3, four CPUs / 1 GiB, SHA256
`533673dfcfd09222788d78df9a89c26be907a3f54cdc4035ebb87675d705c784`.
The full compiler is restored from the frozen runtime record; libbpf is the
existing `.build/sc-fixed-memory/source/tools/lib/bpf/libbpf.a`.
[Context](registered-input-context.csv) and
[admission](registered-input-verifier.csv) retain actual identities and results.
Final manager work is 9,919 instructions, combined work 13,213, and the existing
entry regression 9,162. All use the unchanged 1,000,000 work limit. Source entry
roots process 901/1,013 instructions, with four functions and stack depths
`24+0+0+0`; diagnostic holds remain bounded scheduling controls. The
[provider comparison](registered-input-providers.csv) checks both actual
old/new provider objects against the earlier allocator run; all are identical.
No compiler pass, kernel, native-set declaration or verifier budget changes.
No original Linux function is newly admitted by this runtime step.

[Primary timings](registered-input-timings.csv), native/compiled medians:
loading 6.585/2.561 ms; publication 0.645/4.805 us;
closed-to-publication 363.078/355.593 us; old retirement 67.351/77.552 us.
Registered waiting is 10.959/12.685 ms, including deliberately held admission,
old-call completion, loading, migration controls and observation transport.
Deferral/reopening and execution of the accepted input are later lifecycle
checks on the published graph. Combined publication medians are
427.424/499.822 us because they include held journal work and peer commands.
[Ordinary intervals](registered-input-ordinary.csv), 128 samples per passing
guest, have primary medians 3.126/14.396 us and combined medians 2.416/14.110 us.
They include manager invocations, reads/transport and two original source calls.
The source body adds no switching lookup, but these intervals prove neither
zero total overhead nor a scheduling-independent performance delta.

Native Linux runs separately as the oracle, invoking the original x86 body;
its changed-layout adapter transfers named values around that original algorithm.
The compiled guest executes actual verified BPF policy, generated migration and
Linux source through syscall test-run, with no native source fallback. Both also
run acknowledged BusyBox mount/copy/comparison workloads.
[Filtered Linux traces](registered-input-trace.csv) describe those independent
native kernel paths, not live replacement by the private tested component.
The allocator performs no source callback/timer registration in this test;
the ledger contains its runtime-published exports. General queued object payloads,
source registrations/rearm producers, complete layout-user/context discovery,
physical reclamation and live BusyBox entry integration remain open. A waiting
scalar input is no old-object reference; a captured object would need its own
lifetime/closure accounting. Live BusyBox replaceable share stays zero. No
whole-image batch or new KOperation ran. Raw outputs remain compressed under
all seven cited roots; no canonical IR, BTF or image was copied.
