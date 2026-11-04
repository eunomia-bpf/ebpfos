# Source alignment and verifier storage rules are different obligations

A compiler can reject a valid source instruction by requiring alignment the instruction does not need. Removing that invented requirement still does not make every storage location acceptable to the stock verifier.

## What happened

On 2026-10-08 [52cfe45b](https://github.com/eunomia-bpf/ebpfos/commit/52cfe45b) removed natural-alignment requirements from local unlocked 32/64-bit XADD and CMPXCHG lifting. The instruction descriptors check the actual read/write span. The [P archive](../history/2026-10-10-p-inline-asm-rounds.md) retains the accepted global-storage differential in `results/p-local-arithmetic-global-kvm-20261008.tar.gz`, the local-exchange differential in `results/p-local-exchanges-kvm-20261008.tar.gz`, and the packed-stack rejection in `results/p-local-arithmetic-packed-kvm-20261008.tar.gz`: `misaligned stack access off -15+0 size 8`. The stock verifier was unchanged. The first exchange image lacked descriptors, a separate failure retained in `results/p-local-exchanges-missing-descriptor-20261008.tar.gz`.

## Checked byte offsets can lose atomic alignment

The [list-insertion prototype](../../experiments/proto/archive/loops/llist-add-verified-steps/README.md)
retains a related storage rejection in `results/proto-llist-add-20261014-03/`:
a checked offset stays bounded by 504 but reaches BPF atomic compare-exchange
with variable low bits, producing `misaligned value access off (0x0; 0x1ff)+1024 size 8`.
The native original and its actual LOCK operations already pass 108 calls and
1,152 successor-before-publication checks. The repair in `-04/` keeps the
byte-span/alignment guards and calls a separately verified word-index accessor:
index below 64, address computed as index times eight. It admits and matches
216 compiled comparisons. This exposes alignment to the stock checker; it
adds no source alignment fact, pointer authority or weaker storage check.

## Root cause

The compiler had treated natural alignment as a prerequisite for unlocked machine instructions. Source instruction validity, a descriptor’s span contract and stock rules for BPF storage are distinct obligations; satisfying one does not imply the others.

## Options and trade-offs

Keeping the stronger precondition is conservative but blocks valid Linux accesses. Inventing an alignment fact or relaxing the stock stack rule would be unsound. Lifting the exact unlocked instruction with its real span preserves semantics and leaves storage admission to the stock verifier, at modest compiler/test effort. Copying through aligned scratch memory might change aliasing or concurrent observations and would need a separate argument and performance measurement. LOCK and address-space conditions remain separate. This fits P1/P3/P4 and supplies no whole-image speedup claim.

## Decision and rule location

[Design Compilation and KOperations](../../docs/design.md), the [MC lifter](../../tools/componentizer/plan/asm_lifter.h), and [local instruction effects](../../tools/componentizer/idioms/x86_local_effects.h) own the source-faithful contract; stock storage rules remain stock rules.

## Notice it early

Test the same byte-aligned word in global and stack storage. Inspect the source opcode, LOCK flag, address space and descriptor span independently before attributing a rejection to machine alignment.

## Related lessons

[machine flags and atomicity](machine-flags-and-atomicity.md), [btf layout versus call alignment](btf-layout-versus-call-alignment.md), [descriptor ID drift](descriptor-id-drift.md).

## Private array alignment is not production alignment recovery

The [printk data-tail prototype](../../experiments/proto/archive/loops/data-tail-verified-steps/README.md)
retains another distinction in `results/proto-data-tail-20261014-preflight/`.
Existing MC lowering reports changed4/unmapped1: the reloaded descriptor-array
pointer lacks a value-alignment fact for its scalar LOCK exchange. The private
aligned arrays in `results/proto-data-tail-20261014-01/` supply that fixture
precondition on four pointer loads; existing lowering then reports
changed5/unmapped0, without a new operation. Separate word-index accessors
still check private bounds/alignment, and 466 originals/932 compiled comparisons
match with unchanged stock limits. The two loop cuts are measured under this
private contract. Neither equal record offsets nor these successful fixtures
establish alignment, lifetime or authority for an arbitrary live array pointer;
production recovery remains open.
