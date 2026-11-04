# Linker-reserved storage compiler prerequisite, 2026-10-07

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

The compiler now retains an explicit, zero-filled linker reservation as
ordinary owned LLVM storage and replaces matching source aliases with byte
views of that allocation. In the original RCU source retry,
`__top_init_kernel_stack` becomes the view at byte 16,216 of the source's
16,384-byte reservation. Whole-source dependency selection gets past that
missing symbol and stops at **`init_top_pgt`**, an assembly-defined page-table
object whose initializer is still absent from LLVM.

**The RCU read-side pilot is incomplete.** No Linux function is newly admitted
or executed. The storage compiler fixture passes **2,048 paired four-vCPU
KVM cases**, with zero return or forty-word state differences. Confirmed lane
totals remain **25 accepted/running functions, eight traced, 44,096 paired
cases**. The adjusted-view bound fix is complete; user-memory transfers still
follow the unfinished read-side pilot.

The C++ compiler reads final ELF symbols and the actual linker map. A
location-counter increment supplies an allocation extent; an address-shaped
symbol alone supplies none. The allocation must be inside writable allocated
data, contain no existing ELF object or defined LLVM storage, and have zero
contents or zero-initialized NOBITS semantics. Pending relocations disqualify
it: zero file bytes alone do not establish the loaded initializer. The
compiler allocates source bytes, rather than importing a native runtime
object or its address.

Every selected alias must fit the reservation, including its declared type
and native symbol extent. All aliases share the same allocation. One-past
views retain their offset and supply no readable bytes beyond the allocation.
Alignment padding is not an independent owner. A zero-sized section-start
declaration is not rebound to a smaller unrelated reservation. Ambiguous
reservations or symbols stay unresolved. The rule currently handles declared
alignments through eight bytes; it does not manufacture stronger alignment
from the native address. LLVM verification checks the resulting module.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: `results/v-linker-storage-20261007/verified-final-unit`, `results/v-linker-storage-kvm-verified-20261007`, `results/v-rcu-df-20261007/compiler-final`, `results/v-rcu-linker-storage-verified-20261007`.

[Full technical record and rounds](../../archive/history/2026-10-10-v-verifier-rounds.md#type-closure-rcu-storage).
