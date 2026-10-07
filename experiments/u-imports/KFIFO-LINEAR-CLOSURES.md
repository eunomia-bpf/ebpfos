# Original FIFO linear-output closure — 2026-10-07

**9 compiled / 9 stock admitted / 9 running; two new distinct bodies.**
U's scoped total moves **71/71/71 → 73/73/73**, with private write/consumer
bodies **66 → 68**. This extends the existing original-source closure using
its generic C++ compiler rules; it is not a before/after compiler failure fix.
General locking, allocation/ownership and lifetime-reference proofs remain
zero. The transitional removal is complete; no native bindings, registrations,
caller helpers, routes or fallback are used.

## Original bodies and verifier-native form

The complete record closure from [the preceding proof](KFIFO-RECORD-CLOSURES.md)
remains compiled: `__kfifo_init`, `__kfifo_in_r`, `__kfifo_out_r`,
`__kfifo_out_peek_r`, `__kfifo_len_r`, `__kfifo_skip_r`, `kfifo_out_copy_r`.
Recursive extraction from the saved configured `2d3e88d9f` IR adds:

| Original export | Result and source tail write |
| --- | --- |
| `__kfifo_out_linear` | Clip requested length by available bytes and distance to the physical boundary; optional tail receives `out & mask`, including on empty queues |
| `__kfifo_out_linear_r` | Clip requested length by the source record header; empty queues return before touching the tail; otherwise optional tail receives unmasked `out + recsize` |

Both have native instances in the frozen image map but are absent from the
BusyBox-executed trace. The map identifies source bodies; it supplies no native
import. Eight original FUNC bodies remain in the admitted object's loaded BTF;
the complete constructor is ordinarily inlined in its allocating caller and
retains original instruction scopes. Ten JIT functions / 4,245 bytes include
the driver and observer. No external source implementation or unresolved
indirect call remains.

The existing C++ BTF/IR analysis declares each tail's four-byte unsigned-buffer
write at offset zero. The actual stack cell, descriptor and backing allocation
belong to the verified fixture caller. No annotation establishes a lifetime,
contiguous payload view or new authority. All source branches, memory effects,
signatures, loops and barriers stay. Source constructor/producer/consumers
create and maintain the actual record headers; no hand-built source record
replaces them. The ordinary linear export views the underlying encoded byte
queue, including headers. An unmasked record tail is observed as an integer,
not used as an authorized physical pointer.

The closure has 18 source-write records: seven scalar fields, one borrowed
pointer store, four byte writes through the source descriptor, two symbolic
output byte paths, one source stack cell and three four-byte output-buffer
writes. Section/MC lowering resolves seven assembly sites with zero unresolved
forms; four original memcpy operations become loops. Existing private scalar
analysis recovers 35 caller facts. No product compiler or L1 rule is changed.
[Design and soundness boundary](../../docs/idioms/kernel-writes.md#linear-fifo-tail-outputs-pilot-design).

## Admission and execution

The fixture keeps logical capacities 8/16, byte elements, one-/two-byte
record headers and distinct 64-byte backing / 16-byte input/output storage.
Both new exports run with real tail cells and NULL tail pointers before
consumption, after peek and after draining. Tail cells start with a sentinel
and have adjacent guards. The fixture retains all preceding cursor, return,
descriptor, input, output, complete final backing and guard observations,
adding 24 words of tail/results/guards per case.

Separate **four-vCPU native and BPF KVM guests** match **1,024 paired cases**,
zero differences. Independent reporting checks **75,776 values per guest**:

| Exercised behavior | Count |
| --- | ---: |
| Ordinary linear calls / record linear calls | 6,144 / 6,144 |
| Empty linear states; untouched empty record tails | 1,684 |
| Nonempty record tails beyond the masked physical range | 90 |
| Ordinary lengths clipped at the physical wrap boundary | 174 |
| Truncated record-linear lengths | 424 |
| Wrapped source puts / wrapped headers | 261 / 18 |
| Original whole-record skips | 694 |

Five corruption controls are rejected by the reviewer: masked record tails,
overwritten empty tails, ordinary tails left untouched, corrupted guards and
a missing case. These are report diagnostics, not additional executed proofs.

A fresh load of the **exact same object** in the canonical stock image also
passes. Both stock loads process **59,282 instructions** under the unchanged
1,000,000 limit; maximum states per instruction13, total2,098, peak537.
Fresh libbpf from the delivered removal is used for BTF tools and loading.
LLVM18.1.3, Linux7.1.8 and actual image/library/verifier/object identities
are recorded with raw output. All 31 recorded artifact/producer hashes agree
with retained files after execution. All **327 current M2 host tests pass**.

Limits: scoped private caller storage and valid sequential record protocols.
This does not prove shared publication, synchronization, heap allocation,
ownership transfer, public export lifetime, DMA, arbitrary extents or element
sizes, switching, views, an eBPF boot or BusyBox running on an eBPF kernel.
The stock checker validates actual allocation bounds; guards add differential
observations, not source-subobject admission semantics.

## Reproduction and retained artifacts

```sh
python3 experiments/u-imports/run-write-closures.py --pilot kfifolinear \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --image .build/u-endstate-kernel/arch/x86/boot/bzImage \
  --admission-image /workspaces/canonical/20261006-2d3e88d9f/image.bzImage \
  --libbpf .build/u-clean-libbpf/libbpf.a \
  --build .build/u-kfifo-linear-closures --private-scalar-ranges \
  --results results/u-kfifo-linear-20261007/repeat
python3 experiments/u-imports/kfifo_linear_review.py \
  results/u-kfifo-linear-20261007/repeat/native-kvm.log \
  results/u-kfifo-linear-20261007/repeat/bpf-kvm.log
```

Raw: `results/u-kfifo-linear-20261007.tar.gz`; all files are byte-compared
before deleting their expanded directory. Source, closure/oracle/final IR,
exact object, tools and oracle remain in `.build/u-kfifo-linear-closures/`.
Eight unused intermediates (54,806,000 bytes) are pruned. Large IR/images
are outside `results/`; one kernel build variant is reused without rebuilding.
Another 25 unused intermediates/duplicate text IR from four completed U
builds (192,400,200 bytes) are removed; their source, closure/oracle/final IR,
exact objects and producer tools remain. The removal list is retained in
`.build/u-kfifo-linear-closures/pruned-completed-outputs.json`.
Archive: 49 byte-compared files, 1,646,449 payload bytes; SHA-256:
`75012c1aef9175d14b9f0e8f10f975a201fafdf05ea1ded1caf0dacdf09a5fec`.

Object SHA-256:
`2773a66583d02c30f76f191780d91b80e0cbe68dafcd5ff2060bfd29eaf0856e`.
Final IR SHA-256:
`ef797b4ba496bbad61cd32458736c1149b983e23a155e357c77abed1a6e3fa0e`.

Latest independently published M2 result is **92/21,462** (`84b724b3`),
unchanged by this lane until its independent source/body/execution join.
This proof contributes **two newly measured configured source bodies and
zero BusyBox-traced functions**. It gives no inferred closure gain for other
callers or whole subsystems.
