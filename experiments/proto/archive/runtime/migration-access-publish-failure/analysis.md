# A failed record publication left access with no active record

The [preceding capacity measurement](../migration-access-capacity/README.md)
reached the count representation's boundary with real records. This prototype
measures the separate storage failure between reserving access and publishing
its continuation. The count does not wrap and no cancellation, undo or journal
is used. The actual kernel hash-map failure is the new execution boundary.

## Setup and native oracle

The shared ARRAY value has counter, marker and version (24 bytes). A HASH map
has 4-byte keys, 24-byte continuation values (offset, increment, active) and
`max_entries=1`. A 72-byte ARRAY report stores each source result and the signed
map-update status. [Maps](maps.csv) records actual map information for both
guests; [BTF layouts](layouts.csv) covers all 48 loaded BPF copies.

The common C body reserves access by CAS before trying `record_publish`.
On success it increments the counter and returns, transferring access to the
stored continuation. On failure it records the real negative status, performs
no counter update and returns its positive errno. The cleanup policy subtracts
only its own reservation before returning. Native `record_publish` calls the
libbpf C API's map-update syscall wrapper and returns `-errno` on failure;
BPF calls the ordinary map-update helper against its HASH map. Both use real
Linux map capacity. No host model or fixture boolean supplies the failure.

The native controller creates a fresh real HASH map per trial. It executes the
same C step against native shared storage, loads a continuation through the
kernel map API before completion, then reflects that native body's direct
record store back into the map. Compiled steps store directly through their
map-value pointer. These serialized copy/update operations are the native
storage adapter; they do not implement the body or substitute native execution
for any BPF step. No simultaneous record readers/writers are tested.

## Ordered result

CPU 1 executes every entry and records that CPU. The first parent reserves
original 0→4, publishes active key 0, increments the counter and actually
returns. A second parent reserves 4→8 and publishes distinct key 1. The HASH
is full while key 0 remains active, so all 32 second attempts per guest return
raw status -7; source return is 7. Key 1 remains absent and key 0 is unchanged.
The signed helper/syscall status, presence of both keys and full record values
are retained after every entry.

| Policy | After second publication | Close / early copy | After key 0 completes | Later copy/read |
|---|---|---|---|---|
| No failed attempt | Count 4 | 4→5 / rejects 16 | 5→1 | Copy succeeds, ready=2 read succeeds |
| Leave failed access | Count 8 | 8→9 / rejects 16 | 9→5, no active record | Both reject 16 |
| Release failed access | Cleanup 8→4 | 4→5 / rejects 16 | 5→1 | Copy/read match no-failure control |

Each policy covers sixteen trials. First parent/continuation returns and final
counter/marker match the no-failure control, including the leaking policy. For
trial zero, counter 100, marker 1,000, parent +1 and continuation +3 produce
returns 101/104 and final counter 104, marker 1,000. The successful read with
bias 14 returns 118; the leaking policy returns 16. It retains closed word 5,
not ready=2. Record 0 remains present but inactive; record 1 never exists.
Two actual copy attempts show the retained reservation blocking publication;
this finite run is not a claim of an infinite hang or an inability to repair it.

## Execution and admission

Only attempt: `results/proto-migration-access-publish-failure-20261011-01/`.
Ubuntu Clang 18.1.3 compiles the C body at O2 for native x86 and BPF `-mcpu=v3`.
C++ links the existing canonical static libbpf archive in place. Native and
compiled cases run in separate Linux KVM guests. The runner reuses committed
[transport](../../../../../archive/experiments/proto/archive/native-abi/percpu-gs-origin/run.py), archives that exact source and reads
`.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage` in place. Image SHA256:
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
Linux reports `7.1.8-00269-gb809cfaaf37b-dirty`, #63 PREEMPT_DYNAMIC,
GCC 13.3.0 / GNU ld 2.42. QEMU 8.2.2 uses KVM, host CPU, four CPUs and
1,024 MiB RAM. The image contains project services; fixtures use ordinary
TC/map/atomic/helper verifier/JIT paths. No pristine-image or product-boot
claim is made. Neither boot records WARNING, BUG, Oops or unstable-clock notices.
No timing claim is made.

Each guest completes 48 trials and 320 source entries: 80 parent attempts
(48 publications, 32 real failures), 48 continuations, 48 closures, 96 copy
attempts (64 rejects, 32 migrations) and 48 reads (16 reject). Eighty reservations
are taken, 64 release and 16 remain leaked in the negative cases. Recursion
misses and unexpected errors are zero. Native's completion adapter performs
additional successful map updates; these are not counted as source publications.
There are no diagnostic holds or work loops in the C body.

[Events](events.csv) retains all 640 actual entries. The extractor independently
reconstructs every operation, record, count and return, checks exact native/JIT
history, actual HASH capacity and all map/BTF extents, plus queried translated
and JIT lengths and saved bytes. TC return zero and syscall success remain
separate from source errno returns. [Cases](cases.csv), [summary](summary.csv)
and [attempts](attempts.csv) include all trials and both boots. First builds,
guests and first extraction succeed; executed sources and extraction log remain.

All 48 [admissions](admission.csv) load 208 BPF instructions, 1,042 JIT bytes and
one function. Verification processes 269 instructions with eighteen total and
peak states at the unchanged 1,000,000 work limit. Full level-two logs are
55,744 bytes each, below the inherited 16 MiB buffer. Sources, LLVM IR, objects,
disassemblies, actual machine bytes, identities and guest/verifier logs remain
compressed; no canonical input is copied.

Failure cleanup preserves the existing transferred reservation and restores
the pre-attempt count. Error return alone does not undo that earlier acquisition.
The measured error is HASH capacity exhaustion, not an injected ENOMEM or a
general allocator test. Concurrent publication/consumption, deletion and reuse,
retry, abandonment, owner death, source lock/RCU discipline, real workqueues,
generated continuations, general quiescence and code retirement remain open.
The reservation is a diagnostic, not a proposed per-call charge for the product's
quiescent-state design. No compiler, verifier or kernel rule changes.
