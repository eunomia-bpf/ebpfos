# Replace the parking entry while acceptance is in flight

The mapping-accounting component's parking entry now loads, links, switches
and closes through an independent instance of the existing compiled C owner.
It replaces the earlier fixed bootstrap-loaded entry. Eight actual acceptance
calls run entirely in their old parking version before publication. Their
accepted inputs and the complete owned object survive parking replacement,
management replacement, descriptor rotation, source-code loading and
registration rollback. Separate native/eBPF KVM completes 153 inputs through
354 original Linux calls per guest, with zero failures.

Raw is compressed under `results/rt-parking-handover-20261013-01/` and
`results/rt-parking-handover-regression-20261013-01/`. Both first builds and
both guest pairs pass. No failed experiment or extraction is omitted.
The regression repeats the preceding incoming-work/data-removal race and
completes its 154 inputs/356 calls; no new allocator-layout guest is claimed.
The allocator's earlier generated migration and rollback remain in
[the accounting-runtime analysis](reference-handover-analysis.md).

The in-place image is
`.build/p-native-source-prototypes-20261013/image/arch/x86/boot/bzImage`,
SHA-256 `533673dfcfd09222788d78df9a89c26be907a3f54cdc4035ebb87675d705c784`.
The guest reports Linux 7.1.8 #6 SMP PREEMPT, Clang/LLD 18.1.3, four CPUs.
The retained compiler and seven lowering stages are unchanged; both original
Linux provider objects remain byte-identical. Canonical IR, BTF and image are
read in place. There is no whole-image batch, new KOperation, verifier change,
native runtime bridge or native fallback. Native policy and source bodies
execute only in the separate differential guest.

## What changed

The parking owner is a second instance of the already admitted C program
`rt_runtime_manager`, with its own program references, entry binding,
execution inventory and drain state. It has no call or data relocation into
either parking implementation or either replaceable management implementation.
The compiled guest executes its policy as an independently loaded BPF program;
the native guest uses a separately named instance of the same C owner.
Product load, link, writer, publication and descriptor-lifetime algorithms
stay unchanged. C++ prepares ELF/BTF and controls the test interleavings;
Python restores selected artifacts, builds, transports and extracts.

Each parking version is one BPF object with the same exported prototype and
shared type versions. The versions differ in private before/after markers;
their acceptance semantics are identical. BTF extraction covers the shared
input state and the diagnostic hold map, and the publication-time C linker
checks symbol, prototype and layout contracts. Each candidate is genuinely
loaded through the compiled owner's program-load operation before drain.
Damaging its shared-layout contract returns `EPROTO` while the old version
remains live; repairing that candidate contract permits selection.

The current parking object supplies the map references used to prepare its
successor. The original management object's bootstrap descriptors close
during management replacement and are not retained as future loader inputs.
After each parking retirement, the diagnostic reader also binds to the
current hold map. This follows the closed-descriptor lesson from the
[preceding removal test](parking-removal-analysis.md).

## Calls, publication and ownership

Each trial already has source code absent, one waiting input, an owned full
1,216-byte `mm_struct`, and an old management call held behind closed admission.
Another CPU enters the old parking program and pauses immediately after the
real product writer claim, before it accepts the second input. The parking
owner closes admission. Held-call drain, publication and retirement return
`EBUSY`; a new parking entry returns `EAGAIN` without reserving a frame.
The test supplies no additional producer while parking admission is closed:
that refusal is not acceptance or a conserved source operation.

The pause is released. The original parking call accepts operation
`60000 + trial` with its original flags/page count and returns matching old
version markers. Its actual frame then ends. A fresh drain permits publication;
a delayed stale completion first demonstrates that an expired zero scan
cannot publish. The replacement reserves a pending entry. That entry invalidates
the saved retirement scan, but a new scan of the old version permits the old
program descriptor to close. An actual test-run attempt on that descriptor
returns `EBADF`. An obsolete ownership handle cannot close the replacement.

The newly published parking version refuses a duplicate offer with `EBUSY`
and preserves the original accepted record. Management replacement continues,
then fresh original `vm_stat_account` code handles that input exactly once.
Completed source effects are not restored from an old snapshot. Full input,
execution and object bytes are compared across the publication and rollback
boundaries. Final accounting is 226/13/17/144. The stable shared state map has
one actual kernel identity while nine distinct parking programs are loaded.

| Per guest | Result |
|---|---:|
| Parking loads / closes / publications | 9 / 9 / 9 |
| Held parking calls / matching whole-call markers | 8 / 17 |
| Parking refusals, including layout and retired-descriptor checks | 80 |
| Management loads / closes / publications | 9 / 9 / 9 |
| Original source loads / closes / publications | 17 / 17 / 16 |
| Accepted / completed inputs | 153 / 153 |
| Original Linux calls / BusyBox-generated requests | 354 / 128 |
| Failures | 0 |

## Verification and measurements

[Extractor](extract_parking_handover.py) passes 85 comparisons: 55 fresh complete
native/eBPF streams, 27 preceding removal streams and three unchanged executable
ELF-section controls. The new owner contributes 59 recorded states and 17
actual-call marker records. The fresh removal regression matches the preceding
protocol, including data lifetime, operation multiplicity and completed effects.
Its two management objects and fixed parking entry retain identical executable
sections despite debug-line changes from the source refactoring.

Actual verifier work is 11,074 instructions for each management version,
1,663 for each parking version, and 1,404 for each independent owner. Original
source roots remain 371/359. Every actual load retains the 1,000,000-instruction
limit. The existing storage-writer pause is compiled only in these diagnostic
fixtures. Private version markers are compiled only for parking replacement.

| Median, us | Native | Compiled |
|---|---:|---:|
| Parking preparation | 65,800.055 | 73,813.709 |
| Parking publication | 1.440 | 6.745 |
| Parking retirement | 73.988 | 78.026 |
| Management publication | 1.405 | 6.650 |
| Source publication | 4.310 | 21.681 |
| Whole ordinary entry | 59.307 | 191.410 |

The existing `runtime-parking-timings.csv` field `accept_ns` includes candidate
preparation and the deliberately held acceptance in this mode: medians
66.058/77.183 ms native/compiled. It is not comparable to the prior plain
acceptance measurement. Publication/retirement also include the test-run
boundary and controller transport. Ordinary source calls remain directly bound
and their provider bytes unchanged; these whole-entry timings do not isolate
source-call overhead or prove zero switching cost.

Nineteen adjacent `parking-handover-*.csv` files retain verdicts, complete state,
input and workload histories, contracts, actual kernel metadata, timings,
verifier work and provider comparisons. Each is below 1 MB. Raw logs and selected
build artifacts remain compressed; no raw evidence is deleted.

This is a finite test with fixed layouts and supplied two-record membership.
The owners' own implementations are not replaced in this experiment. Complete
real caller/alias/producer discovery, waits, IRQ/NMI/device holders, arbitrary
interleavings and an all-eBPF boot remain open. Live BusyBox entry replacement
still measures zero; the new result concerns replacement of its private
mapping-accounting runtime and parking dependency.

```sh
python3 archive/experiments/rt-component-runtime/run_load.py --parking-handover --libbpf .build/v-container-kernel-check-20261012/tools/bpf/resolve_btfids/libbpf/libbpf.a --out results/RT-PARKING-HANDOVER
python3 archive/experiments/rt-component-runtime/run_load.py --parking-removal --libbpf .build/v-container-kernel-check-20261012/tools/bpf/resolve_btfids/libbpf/libbpf.a --out results/RT-PARKING-HANDOVER-REGRESSION
python3 archive/experiments/rt-component-runtime/extract_parking_handover.py --run results/RT-PARKING-HANDOVER --regression results/RT-PARKING-HANDOVER-REGRESSION
```
