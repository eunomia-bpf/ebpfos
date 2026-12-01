# Migrate a segmented callback list and its contained pointers

Separate native/eBPF KVM guests pass eight layout replacements of the admitted
RCU group. Each completes 152 requests, 152 calls to each original member,
24 successful copies, eight external-reference refusals, four reverse-default
refusals and eight partial-publication rollbacks, with zero failures. The
preceding ordinary-switch pair also passes unchanged. This advances the
[previous group](segcblist-group-analysis.md); private BusyBox originals stay
at nine, live Linux routing stays zero, and WK receives no new admission credit.

## Changed layout and generated migration

The unchanged 416-byte `rt_segcblist_storage` moves behind an eight-byte
reserved prefix in a 424-byte owned container. Its Linux `rcu_segcblist` and
eight `callback_head` layouts stay unchanged. Both group entries, their static
Linux members, snapshot code and the compiled migration owner are the supplied
users of this one private graph. Both actual emitted storage versions match
the BTF migration plan, while the request prototype and export symbol remain
fixed. The original functions are `rcu_segcblist_advance` and
`rcu_segcblist_accelerate`; their completed WK admissions and BusyBox trace
selection are retained in the preceding analysis. WK's new open-boundary
measurement remains pending.

The existing NULL-only generator cannot move the live list. New product C++
[contained_graph.cpp](../../../tools/componentizer/migrate/contained_graph.cpp)
uses libbpf BTF to enumerate the retained record's struct members and fixed
array elements, including the addresses of pointer cells. The plan contains
39 scalar fields and 21 pointer fields. Each non-NULL pointer must equal an
actual contained subobject address with the same declared pointee type and a
corresponding destination member. Generated C checks **all** pointers before
writing, zeros destination padding, copies scalar members and assigns pointers
to those destination members. It does not copy old addresses or construct
pointers from integer offsets. Tail pointers may target the list's head cell
or a node's next cell; head/next pointers may target the eight callback nodes.
Callback function fields must be NULL under this policy.

Typed subobject matching preserves shared targets and cycles. External,
one-past and non-NULL function addresses have no transferable target and return
`-ERANGE` before stores. Unions, bitfields, unsized arrays, tagged pointer
domains and retained nested-layout changes are unsupported. Reverse migration
also requires the reserved prefix to remain zero. The caller supplies disjoint
stable roots, complete graph ownership and quiesced users; BTF alone proves
none of those premises. The earlier pointer-free and NULL-only generators
remain unchanged.

## Compiled execution and rollback

The project pipeline compiles the generated C, existing migration/program/
effect runtime and storage adapter into the eBPF manager. Each component
version reuses its corresponding manager-owned map and one shared hold map.
After each generated copy, compiled observations compare the **actual** copied
head/next/tail pointers to the destination's actual members. Their selectors,
counts and sequence numbers must equal the active source observation. This
catches stale pointers even though both storage maps remain allocated.

An old request pauses between the two original members while the replacement
is loaded. Closing entry admission prevents new requests and migration while
the old execution record is held. Its actual return permits drain. Compiled C
then claims the one supplied object, invokes the generated copy and publishes
both registrations and the new owned layout in one epoch. New source work
runs before old code is closed. Each guest records nine distinct loaded
programs, nine publications/closes and two retained storage-map identities.
The source still uses direct calls and the independently checked read helper
introduced by the preceding step.

Every trial copies into inactive storage and cancels. The old version reopens
and performs another two-member request; retry migrates that **current** state.
The source call counter progresses to 304, with 40 reset batches, 32 empty
results, 36 wrapped-sequence requests and both acceleration return values.
Four reverse copies with reserved prefix seven refuse before any target write.
Eight further tests set the active head to a real node address in the other
record: copying refuses, both complete records stay unchanged, and cancellation
leaves the old binding current. The test restores that deliberately supplied
reference while users are still quiesced, before any old source call resumes.
No invalid reference is executed by a Linux member.

Each trial also makes the second registration's predecessor stale after a
fresh copy. Publication fails after changing the first registration; its
inverse restores that update and leaves the old code/layout closed and
current. Rebuilding the ledger and obtaining a fresh drain permits a new copy
and successful publication. Final removal reverses the remaining entries.
There are 117 expected refusals and eight publication rollbacks per guest.
These registrations are the runtime's supplied entry routes, not discovered
Linux RCU callback effects.

All 152 case histories, 118 owner/migration observations, eight held records
and verdicts match across native/eBPF. Fifty-six checks per guest compare all
bytes of source or untouched records within that guest: 24 successful-copy
source checks and 32 pairs around refused accesses/copies. Cross-guest graph
comparison uses scalar selectors and meaningful fields; raw kernel addresses
and padding are not treated as portable values. The old and new allocations
remain resident. This establishes neither escaped-reference discovery nor
physical reclamation.

## Attempts, regression and identities

`results/rt-segcblist-layout-20261014-01/` retains one real KVM attempt. Both
source programs admit, but candidate selection still uses the old required
layout contract. The runtime correctly returns `-EPROTO`; attempting migration
with that absent selection returns `-ESTALE`. The controller stops after 17
native component requests, before any migration or replacement. Supplying the
candidate's expected contract fixes selection; the live binding's old layout
remains unchanged until the migration epoch commits. The final controller
also checks complete active-source bytes after successful copies. An early
host-test invocation precedes its tool build and reports a missing executable;
the completed host test then passes. Both diagnostics remain compressed.

`results/rt-segcblist-layout-20261014-02/` holds the final passing pair, exact
source/tool snapshots, generated C/schema/BTF plan, raw verifier and serial
output, and `work.tar.gz`. `results/rt-segcblist-layout-regression-20261014-01/`
holds the passing preceding-switch pair. All five preceding executable objects
and all four complete differential histories match
`results/rt-segcblist-group-20261014-05/`. Both original source-provider
executables also match in the layout run. Thirty-two checks cover those unchanged
artifacts, complete histories, direct member calls, actual layout versions and
the host generator test. A final trailing-space cleanup is followed by rebuilding
both C++ controllers: each complete ELF is byte-identical to its executed
controller. Consumed and final sources plus those checks remain compressed. Twenty-two adjacent CSVs are at most 720,698 bytes.

The generic host test exercises 160 successful copies, preserving cycles,
shared targets, NULL links and pointer-to-pointer cells; 320 external/one-past/
function/default refusals preserve the destination; three unsupported layouts
refuse generation. It supplies no KVM admission claim. Its exact test and
output are retained with the final layout run. Canonical IR/BTF/images are
read in place, and raw outputs are compressed.

All four passing guests use four vCPUs and 1 GiB, P's existing open-boundary
L1 image `.build/p-busybox-open-20261014/image`, Linux 7.1.8 #6 and
Clang/LLD 18.1.3. Image SHA256 is
`2922b6f3174a5d65008254680fb89734b263aea6ae45e0da4f019677cf5c357a`.
The actual libbpf archive resolves under `/var/tmp/sc-native-inline-cr4-20261012/image/`
and hashes to `7adc6c16ff9fc6ea886bb960bda9d524f23bf2928dac3ca0e19efc84661838d8`.
The retained runtime compiler is the preceding frozen project compiler; real
hashes and stage recipes are in the context CSV. Source programs process
10,744/18,859 instructions, with 1,232/1,263 slots and six function records.
The migration owner processes 15,048; the unchanged regression owner processes
4,990. Every limit stays at 1,000,000. No kernel/verifier change, new native
entry, KOperation or whole-image batch is introduced. The separate native
guest links original Linux source IR as native oracle bodies in its controller;
there is no native fallback for component execution in the eBPF guest.

## Timing and scope

| Median, layout run | Native guest | eBPF guest |
|---|---:|---:|
| Candidate preparation, 8 samples | 171.240 ms | 154.226 ms |
| Final copy command, 8 samples | 1.805 µs | 34.820 µs |
| Successful publication, 8 samples | 2.195 µs | 34.790 µs |
| Old-program close, 8 samples | 83.422 µs | 115.045 µs |
| Final migration interval, 8 samples | 370.418 µs | 701.340 µs |
| Broad closed-entry interval, 8 samples | 2,485.018 µs | 2,967.560 µs |
| Ordinary request, 128 samples | 3.175 µs | 29.825 µs |

Copy commands include runtime claiming, generated migration, observations and
transport. The final interval includes the intentional partial publication
failure and retry. The broad closed interval also includes cancellation,
reference/default refusals, test observation and resumed old work, while
excluding preparation. Ordinary request timing includes test-run transport,
entry observations, clocks and scheduling. These concurrently loaded guests
and other workstreams share the host; no speed ranking or isolated switching-cost
claim follows. The unchanged regression eBPF publication/ordinary medians are
6.650/3.750 µs, demonstrating why timings must retain their execution context.
Source members have no runtime lookup or switching counter on their call path;
outer execution records are supplied at the test boundary, not discovered
from all OS frames.

BusyBox tracing confirms native-kernel reach in each guest (see trace CSV).
Those calls are not redirected by this private test. Live caller binding,
RCU callback producer/effect closure, general heap/reference/type-user discovery,
full-context quiescence and physical reclamation remain open. Only the owned
container layout changes here; original Linux types and bodies remain intact.
The maintainer's 80% BusyBox-path execution metric receives no additional credit
from this contained-layout step.
