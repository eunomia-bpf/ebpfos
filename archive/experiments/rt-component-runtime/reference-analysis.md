# Loaded allocator references through publication and quiescence

The compiled runtime now connects an admitted program reference to entry
publication and descriptor retirement. Separate native/eBPF KVM matches nine
independent loads, eight publications, 272 original Linux source calls and nine
closed descriptors. Eight old compiled entries remain in flight while their
replacement loads. Publication refuses until they return and the execution
inventory drains. Seven delayed release commands refuse after the same numeric
descriptor has been reused by a different program.

## Product policy

[Program ownership in C](../../runtime/link/compiled/program.c) builds on the
[previous compiled loader](load-analysis.md), existing typed selection and
execution/drain code. A serialized cold owner allocates a distinct 64-bit
handle for each successful load. The reference retains the descriptor and
prepared/published state. A failed load changes neither reference nor owner;
an occupied reference cannot be overwritten. Descriptor numbers are not load
identities, and overflow refuses before acquiring a descriptor.

Publication requires an actually loaded prepared reference whose handle matches
the selected graph. The existing publication writer then checks closed admission
and a complete unchanged zero drain before publishing the binding and reopening
entry. A failed publication leaves the candidate prepared and the old binding
intact. The sole cold owner serializes reference mutation; ordinary entries
already have their loaded graph and do not inspect reference state.

Retirement carries the handle saved by its command owner. A mismatch refuses
before closing any descriptor. The current bound program cannot be released,
even with no execution holders. A detached published program requires a complete
fresh zero scan of its own handle, checked under the inventory writer through
the actual close. New-version holders can remain active or pending. Unpublished
preparation can be discarded. Current removal instead requires closed admission
and a fresh complete drain, clears the entry binding and closes its owned
descriptor in the same writer. The owner must have removed external registrations
and producers; these operations do not discover them or prove physical JIT
reclamation.

No product size limit is introduced. The two references and two execution slots
are this test's complete inventory. The owner supplies immutable preparation,
exclusive descriptors and complete membership for the affected domain throughout
its lifetime. These are explicit obligations, not a universal discovery proof.
All new policy is C compiled by the project pipeline into admitted eBPF; C++
remains bootstrap and observation code, and Python orchestrates/reports the test.

## Component and actual in-flight calls

The [selected BusyBox allocator helper](pcpu-analysis.md) remains original Linux
`pcpu_block_update`. Each independently loaded component contains its entry,
typed C export, original internal body and diagnostic wait callback. The two
entry variants have different compiled before/after markers; the Linux body and
its original 32-byte layout are unchanged. Calls to that body are direct BPF
subprogram calls bound by the existing typed ELF linker. This is not independent
cross-program instruction patching.

The components share one private owned allocator record through the same
prepared BPF map. The source function updates that record directly. The test
does not transfer source state through input/output copies on each call; its
output record only observes the completed state. The old and new layouts remain
identical in this step. ELF/BTF preparation, map-reference sharing and typed ELF
linking remain bootstrap work.

In each trial, an entry claims its old graph through compiled `begin_bound` and
records its executing segment. A second test thread enters the actual old BPF
syscall program. It calls the source helper, announces entry into a bounded
diagnostic wait, then calls the helper again before returning. The stock
`bpf_loop` helper implements that test delay; expiration fails the trial rather
than truncating Linux work or permitting publication. There is no added loop
limit or switching check in the Linux body.

The main thread loads the replacement through the compiled manager while this
old syscall remains active. It verifies refusal to release the current reference,
closes entry admission, observes a blocked drain and a refused publication, then
releases and joins the old syscall. Both entry markers retain the old variant.
After complete fresh drain, a selection/reference mismatch still refuses. Correct
selection publishes the loaded candidate. A new pending entry is then retained
while retirement of the old reference succeeds; the pending entry's new target
remains valid. Sixteen actual BusyBox requests execute the new program. The
final closed, drained removal clears its binding and closes its descriptor.

The native guest runs the same C policies with Linux syscall adapters, but its
source entries execute the original x86 Linux body separately. Native loads the
same component images for the load/reference baseline; it does not execute
those BPF source programs. Both guests receive 128 acknowledged BusyBox mount,
copy and comparison workloads through the existing FIFO. Live Linux routing
remains native and distinct from the private component.

## Evidence and measurements

[Run 03](../../results/rt-program-references-20261012-03/) first passes the
reference/publication differential. [Run 04](../../results/rt-program-references-20261012-04/)
adds nine failed BTF loads with unchanged ownership and explicit observations
of the still-active syscall. [Run 05](../../results/rt-program-references-20261012-05/)
adds complete switch-window timing. [Final run 06](../../results/rt-program-references-20261012-06/)
separates the diagnostic control map from source storage. All four pairs match
source and complete policy tables; the last three also match in-flight tables.
The compiled manager is byte-identical across these successful runs. Final
component objects differ because their diagnostic control uses its own map.

[Original-loader regression run 09](../../results/rt-compiled-load-20261012-09/)
uses the extended runner without reference mode. Its eight loads, 128 source
calls, sixteen expected refusals and eight closes still match separate native
KVM. [Regression CSV](reference-regression.csv) retains those results.

| Final run 06, each guest | Result |
|---|---:|
| Independent loads / publications | 9 / 8 |
| Linux source calls / completed entry observations | 272 / 136 |
| Complete policy observations / in-flight observations | 56 / 24 |
| Refused current release / live publication | 8 / 8 |
| Stale release commands / actual numeric descriptor reuses | 7 / 7 |
| Failed loads with ownership unchanged | 9 |
| Retired descriptors closed / failures | 9 / 0 |

[Results](reference-results.csv), [source states and markers](reference-cases.csv),
[complete ownership/binding/drain state](reference-policy.csv),
[in-flight observations](reference-inflight.csv) and
[actual program metadata](reference-programs.csv) retain the small key tables.
At all 24 in-flight observations the syscall has not returned, the callback has
announced entry, release has not been signaled and timeout remains zero. Every
loaded program has a fresh kernel program ID; the predecessor remains valid
until permitted retirement. All nine final closed descriptors report EBADF.

[Verifier results](reference-verifier.csv) retain actual admission: the manager
processes 1,481 instructions; each source component processes 645, under the
unchanged 1,000,000 limit. Component variants have 260/262 translated slots,
1,110/1,119 JIT bytes and four functions. Stack depths are 24+0+0+0 for the
components and 192+0+0+56+0+40+0 for the manager. The fixture-free L1 image is
Linux 7.1.8 / LLVM 18.1.3, SHA256
`1d1d9af62b9402bd05f1d4c7090e6010f212f22cb5dc6531be3bd82da1efae08`,
four CPUs / 1 GB, read in place with the prior frozen compiler. This is the
older allocator-test image, not the latest declared-native registration image.

[Timings](reference-timings.csv), final native/compiled medians:
load 4.272/4.135 ms; publication 0.190/1.371 µs; retirement 65.312/70.819 µs.
The close-to-publication window is 129.328/147.074 µs, with ranges
114.104–157.563/45.761–331.068 µs. That full window includes the deliberate
refusal controls, release/join of the old call and repeated scans; it is not
isolated patch cost. Release-to-join medians are 111.142/114.623 µs. Loading
occurs before closing entry and is outside that window. Compiled measurements
include test invocation and observation reads.

[Ordinary entries](reference-ordinary.csv) have medians 2.141/11.381 µs,
including three boundary-manager invocations, two source calls and observation
transport. The reference policy adds no lookup or counter to ordinary source
calls; these measurements do not establish zero total overhead. Eight samples
per loaded guest and shared-host variation do not establish a causal speedup.
[Filtered Linux traces](reference-trace.csv) retain 7,190/7,476 actual allocator
calls, including 4,563/4,750 BusyBox calls, with no recorded trace loss. Those
live kernel calls are distinct from the 272 private source calls.

## Setup failures and remaining scope

[Run 01](../../results/rt-program-references-20261012-01/) and
[run 02](../../results/rt-program-references-20261012-02/) admit the initial
component in native KVM but fail before completing the held-entry trial. Run 02
records a found BTF variable with no selected map descriptor. Source inspection
shows `bpf_map__reuse_fd` can replace the source map's name with the kernel display
name. Retaining the map object selected before reuse fixes the subsequent lookup;
exact before/after names were not logged. These runs have no completed source
comparison and their compiled guests are not run. Original logs remain compressed.

Run 06 gives the diagnostic release flag its own map: updating that flag never
writes back the source record while its syscall runs. Earlier bounded comparisons
remain retained; their whole-map control updates are not a general concurrent
source-store contract. No source state is restored on failed load or publication.

This establishes private program-reference ownership with actual in-flight
entries and compatible shared data. Complete entry/context/reference discovery,
source callback/timer/work ledgers, direct calls between independent component
programs, complete compiled ELF/BTF preparation and coupling independent loading
to the prior layout migration remain open. No physical JIT-reclamation or all
interleavings proof follows. Live BusyBox-path replacement remains zero, with no
80% gain claimed. No new KOperation, native-set entry, kernel change or whole-image
batch was made. Raw artifacts/build work and guest output remain compressed under
the cited results directories; no canonical IR, BTF or image is copied.
