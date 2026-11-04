# Typed PTE store and local TLB flush

Question: what do typed PTE accesses establish under U's landed rule, and what
else is needed for a source `set_pte` plus TLB invalidation?

Setup: a native C++ guest under real KVM owns one writable 4 KiB alias and two
live physical pages. Direct assembly and compiled volatile PTE-field stores
both warm page A, install B, fence, optionally INVLPG, read/write through the
alias, then restore/invalidate A. A separate four-vCPU KVM guest loads seven
small diagnostics against U's unchanged landed image, its approved typed-store
checks, original budgets and existing INVLPG proof service. None is executed.
Fentry argument 2 of `ptep_clear_flush` supplies the actual leaf-PTE BTF type.

Result: 1,024 native updates, zero checks. Without INVLPG all 512 reads/stores
use A; with INVLPG all 512 use B. Both physical pages remain allocated.
Authorized full-width PTE preserve/clear/unproved-PFN-zero stores admit;
missing authority and out-of-bounds stores reject. Fentry INVLPG rejects as
unavailable in that context; the syscall scalar-address version admits.
Four admissions / three rejections; no compiled PTE modification is executed.

What it teaches: `pte_t`'s integer field is not a typed physical-page reference.
The approved checks enforce field authority and bounds, but admission of its
scalar bits does not establish PFN lifetime, permitted mappings, association
with the invalidation address or remote completion. A memory fence does not
replace TLB invalidation. Preserve the source's page-table locking, page life
and shootdown protocol; an opaque native page-table update is not a KOperation.

[Analysis](analysis.md), [CSV](measurements.csv) (1,037 rows, 194,334 bytes),
[lesson](../../../../../archive/lessons/page-table-type-does-not-prove-mapping.md).
Raw: `results/px3-page-table-typed-update-20261010-01/` (host volatile-struct
assignment failure) and `results/px3-page-table-typed-update-20261010-02/`
(both real KVM controls). Compressed raw remains retained. U image is read in
place from `.build/u-nullable-store-kernel/arch/x86/boot/bzImage`, matching
U's published image for kernel `094d11884` plus its private execution fixture.
No product/kernel edit or whole-image batch.

```sh
python3 experiments/proto/archive/native-abi/page-table-typed-update/run.py --out results/<new-run>
python3 experiments/proto/archive/native-abi/page-table-typed-update/analyze.py --out results/<new-run>
```

This is private local remapping, not Linux SMP page reclamation. The native
paths are compiled native code plus visible instructions; no BPF JIT emission
of INVLPG or source-complete compiled MM path is established.
