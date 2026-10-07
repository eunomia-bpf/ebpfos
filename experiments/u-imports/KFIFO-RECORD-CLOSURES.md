# Original FIFO record closure — 2026-10-07

**7 compiled / 7 stock admitted / 7 running; six new distinct bodies.**
U's distinct pilot total moves **65/65/65 → 71/71/71**; private write and
consumer bodies move **60 → 66**. This is newly measured closure coverage
using existing generic C++ rules, not a before/after compiler rejection fix.
General locking, allocation/ownership and lifetime references remain zero.
The transitional removal remains delivered by `a2df0567`; no removed mechanism
is restored or used.

## Complete source and verifier-native form

Extract the original configured-image bodies recursively from the saved
`2d3e88d9f` linked IR:

| Body | Source role | Stock representation |
| --- | --- | --- |
| `__kfifo_init` | Construct descriptor over supplied backing | Complete source constructor in its actual allocating caller frame |
| `__kfifo_in_r` | Write header and payload; advance producer | Private BPF subprogram, original borrowed-pointer writes |
| `__kfifo_out_r` | Copy up to requested bytes; consume whole record | Private BPF subprogram, real stack length-output cell |
| `__kfifo_out_peek_r` | Copy without consuming | Private BPF subprogram, shared compiled copy callee |
| `__kfifo_len_r` | Read source record header | Private BPF subprogram with original pointer loads |
| `__kfifo_skip_r` | Consume header and payload without copying | Private BPF subprogram, original cursor update |
| `kfifo_out_copy_r` | Decode header and perform split copy | Private BPF subprogram, original payload loops and barrier |

All seven have addresses in the saved image map. None is in the pinned
1,012-function BusyBox trace. The helper stays compiled into both consumer
closures. No unresolved source callee or external native implementation
remains. Loaded FUNC BTF includes all six remaining source subprograms;
source instruction scopes identify the inlined constructor. Eight JIT functions
and 3,130 bytes include the driver and observer.

C++ section interpretation and LLVM MC lifting resolve seven assembly sites;
four original memcpy intrinsics become byte loops. C++ BTF/IR analysis records
16 writes: seven scalar fields, one typed borrowed-pointer store, four byte
stores through the descriptor's data cell, two output byte paths, one stack
cell and one four-byte length-output write. The existing private scalar
analysis recovers 27 facts across every caller. Source stores, loads, lengths,
branches, signatures and barriers remain. No kernel/verifier change or new
L1 operation is needed. [Design and limits](../../docs/idioms/kernel-writes.md#record-headers-truncated-consumption-and-skip).

## Execution and independent review

The fixture owns distinct input/output buffers, a 64-byte backing allocation
and a stack descriptor. The source constructor requests 15 or 16 bytes,
rounding to logical capacity 8 or 16; element size is one. Each of two caller
modes uses a one- or two-byte header, with 512 seeds per mode. Original exports
insert, read/consume, insert again, read length, peek, skip and attempt an empty
read. Length and skip are called only on an existing source-created record.
No hand-constructed record header substitutes for the source producer.

Separate native and eBPF four-vCPU KVM guests produce **1,024 identical pairs**.
The native oracle compiles the original extracted assembly/intrinsics without
the instruction lifts. Independent Python reporting computes the record
protocol from byte arrays and checks **51,200 values per guest**: every return,
intermediate cursor/header/buffer state, complete final backing, complete
input, pointer identity and guards. Coverage:

| Operation/path | Cases |
| --- | ---: |
| Accepted puts / rejected puts | 1,388 / 660 |
| Accepted zero-length records | 126 |
| Wrapped puts / wrapped headers | 261 / 18 |
| Reads / truncated reads | 694 / 277 |
| Peeks / truncated peeks | 694 / 289 |
| Wrapped payload copies | 127 |
| Skips | 694 |
| Empty reads / empty peeks | 1,354 / 330 |

A zero payload can return zero on successful insertion; observations of header
and cursor transitions distinguish it from rejected insertion. Truncated reads
consume the full original record; peek preserves the cursor. All backing tail
bytes, input and guards agree with the independent model.

A fresh load of the exact object in the canonical image also passes. Both
stock loads process **39,939 instructions**, unchanged 1,000,000 limit;
maximum states per instruction9, total1,328, peak282. Stock verifier source
identity and all actual images/inputs/producers are recorded with raw output.
The existing M2 host suite passes all 318 tests. All 31 recorded artifact and
producer hashes agree with the retained files after the run.

Limits: private nonaliasing caller storage, byte elements, bounded fixture
sizes and valid sequential caller protocols. Heap allocation/free, ownership
transfer, shared publication/synchronization, concurrency, arbitrary extents,
public independently verified consumer exports, switching and all-eBPF
boot/BusyBox are unproved. The stock checker checks actual map extents, not
every C subobject separately; reported guards and bytes detect fixture errors.

## Reproduction and recorded artifacts

```sh
python3 experiments/u-imports/run-write-closures.py --pilot kfiforecords \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --image .build/u-endstate-kernel/arch/x86/boot/bzImage \
  --admission-image /workspaces/canonical/20261006-2d3e88d9f/image.bzImage \
  --build .build/u-kfifo-record-closures --private-scalar-ranges \
  --results results/u-kfifo-record-20261007/repeat
python3 experiments/u-imports/kfifo_record_review.py \
  results/u-kfifo-record-20261007/repeat/native-kvm.log \
  results/u-kfifo-record-20261007/repeat/bpf-kvm.log
```

Raw output: `results/u-kfifo-record-20261007.tar.gz`; cited source,
closure/oracle/final IR and exact object stay under
`.build/u-kfifo-record-closures/`. Unused build intermediates are pruned.
All 45 raw files were byte-compared with their archive before deleting the
expanded directory; eight unused outputs (54,764,492 bytes) were removed.
Archive SHA-256:
`51fae64d7ad4c3e9e6ec89eb26b493d75d63e3f6b4c4574d05d540ff636d77b0`.
Canonical saved IR/BTF/config/image are unchanged from the
[earlier FIFO closure](KFIFO-SOURCE-CLOSURES.md); the persistent `vmlinux`
discrepancy prevents a fresh ELF denominator.

Object SHA-256:
`7adb32260c4dea10c28201f3fde79930720a0f43fb4794aa16910622793b967b`.
Final IR SHA-256:
`fb76cad7daeb9235ce3b6b42afac957fc215e27399456811486247cb571f93ab`.
Latest independent M2 headline remains **91/21,462** (`d0a17b51`, +0 here),
pending its independent join of this new proof. BusyBox-traced credit is zero.
