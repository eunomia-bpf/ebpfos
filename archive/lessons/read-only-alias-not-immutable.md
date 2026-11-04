# A read-only mapping did not make its shared bytes immutable

A Linux mapping's write permission is a property of that virtual address. Another mapping can write the same physical storage, so treating every readable, read-only address as a constant source would permit stale values and remove real shared-memory observations.

## What happened

On 2026-10-10 [6b7692cd](https://github.com/eunomia-bpf/ebpfos/commit/6b7692cd) ran the [store-permissions control](../../experiments/proto/archive/native-abi/nofault-store-permissions/README.md) in four-vCPU x86 KVM, Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63. Present 4-KiB `vmap` entries had the same physical-page number and different write bits, with CR0.WP enabled. All 3,072 stores through the writable alias succeeded and their expected bytes were visible through the read-only alias. All 6,144 compiled eight-byte probe reads through that alias succeeded and matched the native observation. The instrumented read program admitted at 86 BPF instructions/397 JIT bytes; it did not perform these stores. Clang 18.1.3/BPF v3 compiled the reader, and GCC 13.3 compiled the native module.

The [784-record CSV](../../experiments/proto/archive/native-abi/nofault-store-permissions/measurements.csv) records mapping permissions, final destination samples and read values; per-call counters checked the 16 repetitions behind each case sample. Compressed commands, serial, native/BPF instructions and admission records remain at `results/px3-nofault-store-permissions-20261010-01/`. Stores and reads were sequenced in the fixture, including real hard timer callbacks; no concurrent-writer or TLB-transition claim follows.

## Root cause

Both virtual mappings refer to one physical page, and writes through the writable mapping change that shared storage. The observed values establish alias visibility in this control. Inference: a compiler that equated mapping read-only permission with immutable object contents could incorrectly fold subsequent loads; no such product miscompilation was observed here.

## Options and trade-offs

Retaining source loads preserves updates with runtime load cost and possible stock pointer/bounds work. Folding only genuinely immutable initializers can reduce those costs but requires the source storage and alias facts, with more analysis effort. Folding from one mapping's read-only bit is simpler and would lose the observed updates. Making a private snapshot costs memory/copy time and changes Linux sharing and identity. These alternatives must preserve the memory observations and ordering required by [Design P3/P4/Data](../../docs/design.md); constant values never grant pointer or write authority. The control measures no load speed, general memory model or whole-image gain.

## Decision and rule location

[Design P4](../../docs/design.md) owns source memory effects; [the constant-table idiom](../history/idioms/constant-tables.md) distinguishes immutable source storage from mutable observations. This lesson adds no runtime immutability gate or new compiler rule. The native control is evidence for an obligation, not implementation of a current compiled kernel memory model.

## Notice it early

Compare physical-page identity, each mapping's permissions and values before/after a write through the other alias. Ask what can modify the storage, rather than only whether this pointer can write. Keep a mutable-alias negative control beside a proposed constant-load lowering.

## Related lessons

[Readable mapping versus store permission](read-only-alias-nofault-stores.md), [mutable table loads stay live](mutable-table-loads-stay-live.md), [immutable scalar fields](immutable-record-field-selection.md), [typed memory and the memory model](typed-memory-model.md).
