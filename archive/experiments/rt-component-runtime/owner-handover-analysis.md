# Replacing a runtime owner while its child retains state

The parking owner's compiled C implementation now has two independently loaded
versions, managed by another instance of the same compiled runtime. Separate
native/eBPF KVM completes eight replacements during actual held owner calls.
The child parking component keeps its live reference and pending reservation
through retirement of the old owner. The new owner completes that reservation
with the caller's returned ticket. All 132 comparisons pass.

## What is replaced

The original target remains Linux `vm_stat_account`, with the chosen private
full `mm_struct` and real BusyBox-related admission recorded in the preceding
analyses. Its management and parking entry programs already have independent
owners. This step replaces the parking owner's `rt_runtime_manager` entry
itself, rather than adding another Linux function to the target.

Both owner objects contain the existing C load, reference, execution, drain and
link functions as subprograms. The outer compiled owner loads and selects each
candidate using its symbol, BTF prototype and type versions, publishes it after
drain, and closes the retired descriptor. The two versions retain identical
owned-state layouts and policy; private entry/exit markers distinguish their
actual execution. The diagnostic request is 40 bytes, including the two marker
fields. The ordinary private-reply request remains 32 bytes when this mode is
absent. Both candidate contracts agree, including `rt_runtime_request`,
`rt_runtime_owner` and the diagnostic hold control type.

C++ prepares the ELF/BTF objects, reuses their owned maps, submits requests and
arranges the interleaving. The publication, execution reservation, drain and
descriptor ownership decisions remain in C compiled through the project's
pipeline. Python orchestrates and extracts evidence. No native dispatch
mechanism, new KOperation or verifier change is introduced. The outer owner's
own implementation remains fixed in this test; this does not establish
replacement of every runtime layer.

## Held calls and the child reservation

Each trial prepares a replacement while the current owner still owns a
published parking entry. Caller A enters the old owner and reserves slot 1 in
the child's execution inventory. It then pauses after writing its private
reply, with the child's writer released. Caller B enters that same old owner,
receives `EBUSY` for the occupied child slot and returns.

The outer owner closes admission. A's actual old owner frame blocks drain,
publication and retirement; a new owner entry receives `EAGAIN`. After A
returns, its entry/exit markers both identify the old version, and the caller
retains its positive reservation ticket. Only then does the outer owner publish
the new implementation and close the old descriptor. Execution through that
retired descriptor returns `EBADF`; an old handle cannot retire the new one.
Stale scans are refused and refreshed before either publication or retirement.

The child's pending record is independent of the old owner code's frame. It
remains pending across the replacement, preserving the complete control prefix
through the reference, binding, execution and link records. The test compares
those bytes before and after publication, and reads the child's actual program
descriptor after closing the old owner. The new owner sees that the pending
child record still blocks child drain, then completes it with A's saved ticket.
No Linux source operation ran for this unexecuted prelude. Accepted source
inputs remain owned throughout the later parking and management replacements.

The shared owner map is retained by the new object's map references. Preparation
keeps the map objects obtained before descriptor reuse, since reuse can change
their display names. Observation binds to the current owner's retained map
object after publication, rather than a closed bootstrap descriptor. These are
applications of the existing map-lifetime lesson, not new admission checks.

## Actual execution and comparisons

| Raw root under `results/` | Outcome in each separate guest |
|---|---|
| `rt-owner-handover-20261013-01` | Eight held owner replacements; nine loads, publications and closes; 72 expected refusals; 250 whole-call marker records |
| `rt-owner-handover-regression-20261013-01` | Preceding private-reply protocol unchanged, without replacing owner code |

Both first builds and all four guests pass. Each guest completes 153 inputs
through 354 calls to the original Linux body, including 128 BusyBox-generated
requests. Both owners retain all sixteen private tickets. The workflow still
performs eight held management and parking replacements, registration rollback
and storage-reference rotation. Source programs load/close 17 times with 16
publications. Final accounting fields remain 226/13/17/144, in the complete
1,216-byte owned object.

[The extractor](extract_owner_handover.py) checks 64 fresh complete native/eBPF
streams, 30 preceding private-reply streams, 30 complete child/source streams
that stay unchanged through owner replacement, and eight executable-section
comparisons. The latter compare both management objects and both parking
versions across the regression and the new replacement run. Both original Linux
provider objects also remain byte-identical. Thirty-five outer control records,
sixteen child snapshots and all 250 marker records are retained individually.
All markers identify the same version at entry and return. Each guest loads
nine distinct owner programs sharing one owner-state map.

The image is read in place from
`.build/p-native-source-prototypes-20261013/image/arch/x86/boot/bzImage`,
SHA-256 `533673dfcfd09222788d78df9a89c26be907a3f54cdc4035ebb87675d705c784`.
The four-CPU, 1-GiB guest reports Linux 7.1.8 #6 SMP PREEMPT with Clang/LLD
18.1.3. The retained compiler and seven lowering stages are unchanged. Nineteen
adjacent `owner-handover-*.csv` files retain the outcomes, complete source/input
histories, contracts, actual metadata, verifier work and timings; each is below
1 MB. Both raw roots and selected build artifacts remain compressed. No
canonical IR, BTF or image is copied, and no whole-image batch is run.

## Costs and limits

| Primary run median, us | Native | Compiled |
|---|---:|---:|
| Owner code publication | 25.175 | 19.556 |
| Owner code descriptor retirement | 123.295 | 87.811 |
| Management publication | 26.260 | 36.920 |
| Parking publication | 33.505 | 62.115 |
| Whole ordinary source entry | 119.895 | 191.602 |

Candidate preparation medians are 116.229/57.999 ms native/compiled and include
object preparation, admission and observation. Publication timings start after
the held frame returns and the final fresh scan; they exclude deliberate hold
duration and candidate preparation. They include the test-run boundary and
controller transport. Two independent runs and shared-host scheduling do not
isolate a causal performance difference. Source calls remain directly bound;
their unchanged executable bytes add no runtime lookup. Whole-entry timings do
not measure the cost of the source call alone. The additional outer reservations
track owner commands in this test, not ordinary Linux source calls.

Each marked owner has 1,247 bytecode slots, eight function records and 2,892
processed verifier instructions. The preceding unmarked private-reply diagnostic
uses 2,887. Management and parking remain 11,074/1,663, with source roots
371/359. Every actual load retains the 1,000,000-instruction limit. These work
counts are admission evidence, not execution-speed measurements.

This is a supplied private inventory with explicit entry transport. Arbitrary
real caller/alias/producer closure, IRQ/NMI/device participation and an all-eBPF
boot remain open. Live BusyBox entry replacement remains zero; original Linux
admission gains zero in this step. The earlier allocator layout migration and
rollback remain recorded; no new layout change or layout-change guest is
claimed here. Native Linux and the compiled source bodies run in separate
oracle and compiled guests.

```sh
python3 archive/experiments/rt-component-runtime/run_load.py --owner-handover --libbpf .build/v-container-kernel-check-20261012/tools/bpf/resolve_btfids/libbpf/libbpf.a --out results/RT-OWNER-CODE
python3 archive/experiments/rt-component-runtime/run_load.py --owner-replies --libbpf .build/v-container-kernel-check-20261012/tools/bpf/resolve_btfids/libbpf/libbpf.a --out results/RT-OWNER-CODE-REGRESSION
python3 archive/experiments/rt-component-runtime/extract_owner_handover.py --run results/RT-OWNER-CODE --regression results/RT-OWNER-CODE-REGRESSION
```
