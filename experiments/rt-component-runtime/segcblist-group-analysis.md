# Switching Linux's segmented callback-list functions

Separate native/eBPF KVM guests pass eight replacements of a two-function
RCU group under the BusyBox request workload. Each guest completes 144
requests, 144 calls to each original Linux member, nine loads/publications/
closes, eight held calls and eight partial-publication rollbacks, with zero
failures. This is execution on private component-owned lists; live Linux
routing remains zero and WK's open-boundary measurement receives no credit.

The group is `rcu_segcblist_advance` and `rcu_segcblist_accelerate`, exported
from the same Linux source file. Both update the same segment tails, lengths
and grace-period sequence numbers. WK's completed `20261013T184705Z` worklist
records own-body admission and closed paths for both. The canonical BusyBox
trace records six and sixteen calls respectively. Prepared units 5931/5932
contain their complete bodies, no indirect calls, no assembly and no native
imports. Their length-moving helper is already inlined and is not a third
credited member. Both appear in the open-boundary measurement's source list;
[the new scoped measurement](../../archive/history/wk-runs/wk-busybox-open-scoped-20261014.md)
is still pending at this publication.

## Loading, storage and calls

`run_segcblist.py` selects only the two source units, reads canonical inputs
in place, and uses the retained project compiler from
`results/rt-vm-registered-direct-20261013-02/`. A second version uses ordinary
LLVM O3 optimization. The compiler checks separately emitted symbol, BTF
prototype and layout versions before assembling each complete component.
The Linux members become static subprograms of the entry, called directly
once each. Generated read helpers retain their independent global contracts.
There is one BPF object per version and no component lookup on either source
call. Existing compiled C owns program loading, typed selection, entry
registration, drain, publication, inverse application and old-program close.
The C++ controller supplies ELF preparation, workload transport and observations.

The C++ BTF header generator emits the actual 120-byte `rcu_segcblist` and
16-byte `callback_head` declarations. One retained 416-byte storage object
contains the list, eight callback nodes, a 160-byte scalar observation and a
marker. All nine admitted programs reuse one actual storage map. The list's
head, next links and four tail addresses remain real pointers into that
storage; they are never replaced by integer node numbers. Observations encode
those addresses as selectors so separate guests can compare topology without
comparing kernel addresses. They include every segment length/sequence/tail,
head, node order, NULL callback function and list flag. Callback functions
are never registered or invoked by this test.

Four initial segment distributions include gaps and an empty list. Forty
reset batches and subsequent requests exercise ready and pending callbacks,
both acceleration return values and sequence-number wrap. Each guest has
32 empty results and 36 requests whose supplied sequences wrap. All 144
returned observations and retained observations match, as do all 34 owner/
registration observations and eight held-call records. Source-member call
counts progress to 288. This compares meaningful list fields and graph
structure, not all padding or raw pointer bytes.

## Quiescence and reversal

The BusyBox producer sends 128 acknowledged ordinary requests. Eight more
requests pause after `advance` and before `accelerate`; another eight run
immediately after publication. While the old request is held, compiled C
loads the next version, closes admission and refuses drain, publication,
old-code release and a new entry. The old request then finishes entirely in
its original version. After its actual return and the supplied execution
record's release, the runtime drains and publishes both registered routes in
one epoch. Before retiring old code, a new request completes in the new
version on the same list.

An injected stale predecessor on the second registration fails after the
first registration has changed. Its inverse restores the first update, the
old binding stays closed, and the complete list observation is unchanged.
Rebuilding the ledger and obtaining a fresh drain permits retry. Removing the
last version reverses its registrations. Each guest records 49 expected
refusals and eight reversals. These are the runtime's two supplied entry
registrations, not effects discovered in Linux RCU callback registration.

## Counterexample and compiler repair

Raw `results/rt-segcblist-selection-20261014-01/` records the focused source
selection. Attempt `results/rt-segcblist-group-20261014-01/` fails the host
entry build: the matching BTF header defines `len` as plain `long`, while the
initial transport assumed an atomic counter. Two accesses are corrected to
the generated declaration. No guest runs in that attempt.

Attempts `results/rt-segcblist-group-20261014-{02,03}/` each run one KVM guest.
The first component load returns EACCES after 180 processed instructions,
before any component request executes. Blanket LLVM internalization made the
generated untrusted reader static. The verifier then sees a scalar reloaded
from the list's tail slot and refuses its next dereference. Replaying with
WK's current type pass in attempt 03 reaches the same failure. Its actual
plugin hash and full diagnostic remain in that run; this does not establish
a different type-pass admission result.

The product repair is [context_object.cpp](../../tools/componentizer/component_link/context_object.cpp).
It uses LLVM's internalizer to retain requested exports and compiler-generated
checked readers, preserving each reader's existing global BTF contract and
body. It grants no writable pointer or new lifetime. Final verifier logs name
the read helper's independent successful check on every load. Source provider
and runtime executable sections match rejected attempt 02. The original
Linux bodies, stored pointers, verifier rules and limits are unchanged.
Attempt 04 catches an unintended three-item build tuple in the orchestration;
it is corrected before KVM. The host regression also checks actual linkage,
retained untrusted debug tags, volatile reads and exported data.

Final raw `results/rt-segcblist-group-20261014-05/` contains both passing guests,
compressed serial/output/verifier logs, source snapshots, compiler tools,
BTF contracts, build records and `work.tar.gz`. Thirteen comparisons cover
full differential histories, state progression, unchanged executable sections,
direct member calls and the packaging regression. An initial extraction
pattern expected a different spelling of the verifier's named-success line;
the retained failed extraction is corrected to the actual `Func#` message,
without changing the guests. All eighteen adjacent `segcblist-group-*.csv`
extracts are below 1 MB.

## Measurements and limits

The four-vCPU, 1 GiB KVM guests use P's open-boundary L1 image
`.build/p-busybox-open-20261014/image`, Linux 7.1.8 #6, Clang/LLD 18.1.3.
Actual image SHA256 is
`2922b6f3174a5d65008254680fb89734b263aea6ae45e0da4f019677cf5c357a`.
The actual libbpf archive resolves under `/var/tmp/sc-native-inline-cr4-20261012/image/`
and hashes to `7adc6c16ff9fc6ea886bb960bda9d524f23bf2928dac3ca0e19efc84661838d8`.
P records 1,383/1,480 supplied boundary symbols and 1,524 registered IDs;
this group requires none of those Linux imports. No kernel change,
KOperation, new native entry, verifier-budget change or whole-image batch is
introduced. The oracle links independently selected original Linux IR into the guest
controller as native code; it runs in the separate native guest, without a
native fallback in the eBPF guest.

| Measurement, median | Native guest | eBPF guest |
|---|---:|---:|
| Candidate preparation, 8 samples | 109.716 ms | 84.012 ms |
| Successful publication, 8 samples | 1.480 µs | 6.455 µs |
| Old-program close, 8 samples | 82.822 µs | 85.682 µs |
| Closed entry through publication, 8 samples | 380.099 µs | 479.541 µs |
| Ordinary two-member request, 128 samples | 1.630 µs | 2.465 µs |

Preparation includes actual candidate verification in both guests. The broad
closed-entry interval excludes preparation and includes held return, refused
operations, intentional partial publication and retry. Ordinary timings include
the entry's observations, test-run transport in the eBPF case, clocks and
scheduling; they do not isolate source execution or switching overhead.
Source providers contain no runtime switching call or per-call switching
counter. The controller supplies execution records at the outer test boundary;
this does not establish automatic discovery of all kernel execution contexts
or zero measured overhead for real Linux callers.

Each source program has six function records and 1,232/1,233 instruction
slots. Successful loads process 10,744/10,734 instructions; the unchanged
compiled owner processes 4,990, all at the unchanged 1,000,000 limit. BusyBox
ftrace records 923/885 native `rcu_segcblist_advance` events in the native/eBPF
guests; these show workload reach, not replacement of those live native calls.

The private executed BusyBox-original inventory grows from seven to nine.
Live caller binding, whole-kernel object/reference discovery, RCU producer
closure and callback effects remain open. The reader repair handles the
existing read-only contract; it does not recover arbitrary stored-pointer
write authority. No RCU layout migration is claimed here: the preceding
ChaCha container migration is the completed layout step. Applying the runtime
to actual admitted BusyBox caller groups and their checked native imports
remains the route toward the operator's 80% execution-path goal.
