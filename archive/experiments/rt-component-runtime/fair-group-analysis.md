# Switching Linux's fair-scheduler average and eligibility functions

The selected component contains `avg_vruntime` and `vruntime_eligible`.
Both operate on the same runqueue and current scheduling entity. The first
updates the weighted virtual-time average and zero point; the second tests
eligibility using signed 128-bit products. WK's completed
`20261013T221458Z` table records admission and complete call closures for
both, units 4439/4441. The canonical BusyBox trace records 48/13 calls.
Neither selected unit has a remaining Linux callee, indirect call or assembly.
`entity_lag` was inspected but excluded because its prepared ABI promotes an
argument. The selected pair therefore exercises no native-set import.
WK's newer open-boundary measurement was still pending during selection.

## Component and retained state

`run_fair.py` reads the canonical and prepared images in place and extracts
only these two functions. Independently selected original Linux IR supplies
the separate native oracle. The compiled version uses the retained project's
seven-stage compiler; version two additionally uses ordinary LLVM O3.
Separate objects must match by symbol, BTF prototype and type version before
the complete object is assembled. Both original bodies remain static
subprograms, with one direct call each from the entry. Generated checked
readers retain their independent global contracts. There is no lookup or
switching counter inside either Linux body.

The generated declarations reproduce the actual 256-byte `cfs_rq` and
256-byte `sched_entity`. One 640-byte owned record contains both, an 88-byte
observation and a marker, with 64-byte alignment. Its `curr` field contains
a real pointer to the owned entity or NULL. No integer substitutes for that
pointer in executed storage. All nine loaded programs share the same map.
Only the eight address bytes of `curr` are normalized to a selector in the
output copy; the remaining complete record, including unused fields and
padding, is compared between guests.

Eight input patterns cover empty state, positive and negative weighted sums,
an absent current entity, a current entity off the runqueue, current-only
state, mixed weights and two scaled-weight cases. Requests include wrapped
virtual times and probes separated by 2^62/2^63. Ordinary requests retain
the preceding zero point and weighted sum; initialization happens only at
the start of a batch. The entry supplies bounded aggregate input changes
between calls, then executes the original Linux functions unchanged.

## Replacement and inverses

The existing compiled C runtime owns loading, typed selection, admission
closure, execution records, draining, both entry registrations, publication,
inverse application and old-program close. The C++ controller prepares ELF
and provides the BusyBox request transport and observations.

The BusyBox producer supplies 128 acknowledged requests. Eight additional
requests pause between the average update and eligibility test. While each
old request is held, the runtime refuses draining, publication, old-code
release and a new entry. The old request completes both members in its
original version before publication. A subsequent request completes in the
new version on the retained state before old code is closed.

Each trial also makes the second registration's predecessor stale. The first
registration has already changed when this fails; its inverse restores it,
the old binding stays closed, and state is retained. Rebuilding the ledger
and draining again allows publication. Removing the final version reverses
its registrations. These are two supplied runtime entry effects, not Linux
scheduler callback/timer/work registrations discovered automatically.

## Counterexamples and repair

Raw `results/rt-fair-selection-20261014-01/` retains selected units, WK
records, BTF layout diagnostics and host tests. The diagnostic model helper
initially failed to compile because LLVM's JSON object needed an explicit
copy into a JSON value; its corrected output identifies the link mismatch.
The initial helper source and a replayed failing syntax-check log are retained.

`results/rt-fair-group-20261014-01/` stops before any guest: the separately
emitted provider and caller disagree on the enclosing runqueue's type version.
The provider emits forward declarations for pointer targets; the caller emits
complete records. The common C++ BTF model had described those as different
nominal pointer types. It now retains the same struct or union name for both
forms. It continues to hash complete embedded layouts, pointer tags, integer
representations and callback prototypes. It supplies no complete layout for
an opaque exported type and no pointer access authority.

Five real Clang BTF regression fixtures check a forward-declared struct,
complete struct, changed pointee layout, union and tagged pointer. The first
three have equal pointer-containing representations; struct/union and RCU
tag distinctions remain. Existing field-width, inline-layout, pointer-tag and
ownership controls also pass. Pointee users still require their own layout
contracts; an unchanged pointer representation never certifies a changed
pointee layout.

`results/rt-fair-group-20261014-02/` passes the separate-object contracts,
then catches a controller build conflict. Internal tools headers define
different `u64`/`s64`, `atomic_t` and `list_head` declarations from the actual
Linux BTF. Giving UAPI headers precedence keeps the exact generated source
declarations in the controller. No guest runs in that attempt.

Final raw `results/rt-fair-group-20261014-03/` contains the separate passing
native/eBPF guests, compressed verifier/serial/workload output, compiler and
source snapshots, BTF contracts and `work.tar.gz`. Each guest passes 144
requests, 144 calls per member, nine loads/publications/closes, eight held
calls, eight rollbacks and 49 expected refusals, with zero failures. Four
complete differential histories match: 144 request records, 34 owner/registry
records, eight held-call records and the verdict. Forty reset batches include
54 negative weighted-sum observations and 36 wrapped probes per guest.

Fourteen checks cover those histories, complete retained state, version
progression, direct calls and independent readers. The compiled runtime's
executable sections match the preceding passing RCU group. Both complete
source providers match pre-guest host attempts; both final component programs
match attempt 02. Neither BTF normalization nor controller header precedence
changes their executable instructions. All eighteen adjacent `fair-group-*.csv`
extracts are at most 242,898 bytes.

Review of the initial host controls found that Clang had omitted the unused
complete pointee descriptions, making the first three fixtures all forward
declarations. The corrected fixtures retain backing objects and assert actual
4/24-byte complete target records before comparing versions. The corrected
host suite passes against the same C++ model; the original test log and
correction record remain compressed in the selection directory. No executed
component or runtime changes during that correction.

## Measurements

Both four-vCPU, 1 GiB KVM guests use P's open-boundary L1 image
`.build/p-busybox-open-20261014/image`, Linux 7.1.8 #6, Clang/LLD 18.1.3.
Its actual SHA256 is
`2922b6f3174a5d65008254680fb89734b263aea6ae45e0da4f019677cf5c357a`.
The actual libbpf archive resolves under
`/var/tmp/sc-native-inline-cr4-20261012/image/` and hashes to
`7adc6c16ff9fc6ea886bb960bda9d524f23bf2928dac3ca0e19efc84661838d8`.
The frozen compiler identities and seven lowering stages are in the context
CSV and retained `compiler-record.json.gz`; the common BTF model is built
from this change. No new native frontier is needed by these two functions.

| Measurement, median | Native guest | eBPF guest |
|---|---:|---:|
| Candidate preparation, 8 samples | 45.117 ms | 36.714 ms |
| Successful publication, 8 samples | 1.470 µs | 8.575 µs |
| Old-program close, 8 samples | 75.398 µs | 90.477 µs |
| Closed entry through publication, 8 samples | 335.816 µs | 600.002 µs |
| Ordinary two-member request, 128 samples | 1.400 µs | 2.895 µs |

Preparation includes actual candidate verification in both guests. The broad
closed-entry interval excludes preparation but includes held return, refused
operations, intentionally failed publication and retry. Concurrent workstreams and
guest scheduling affect these timings; no speed ranking is inferred.

The two component versions have 564/565 instruction slots and eleven function
records. Successful source-program loads process 2,282/2,284 instructions,
including six named independent checked-reader successes per load. The
unchanged compiled owner processes 4,990. Every verifier limit remains
1,000,000. BusyBox ftrace records 8,708/9,009 native `avg_vruntime` events in
the native/eBPF guests; those show workload reach, not replacement of these
live native calls.

## Scope

These are original Linux bodies executing on private owned scheduler state
under a BusyBox workload. Live scheduler entry routing remains zero; this
does not switch Linux's actual runqueues. The private executed BusyBox-original
inventory grows from nine to eleven, with
no new WK admission credit. Real caller binding, discovery and quiescence of
all scheduler users, source effect integration and physical reclamation remain
open. This step does not introduce a new layout change; the preceding RCU
record migration remains the completed layout step.

No kernel change, KOperation, native entry, verifier-budget change or
whole-image batch is used. Ordinary timings include entry observations,
transport, clocks and scheduling. They do not isolate source call cost or
establish zero measured switching overhead for real Linux callers.
