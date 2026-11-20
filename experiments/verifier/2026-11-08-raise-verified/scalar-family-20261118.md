# `invalid mem access 'scalar'`, 1,435 rows, split by the refused instruction

Census 950 (`raw/verified-census-20261118T040227Z`, kernel `28a07c914`,
image 5,014,528 B). Every row whose `diagnostic` ends in
`R<n> invalid mem access 'scalar'`. The refused instruction is the last
`N: (op) ...` line above the refusal.

## Load or store

| refused instruction | rows | example |
|---|---:|---|
| load (`61`, `79`, `71`, ...) | 1,297 | `r1 = *(u32 *)(r1 +0)`, `stage_microcode` |
| store, 64-bit | 76 | `*(u64 *)(r3 +0) = r1`, `kthread_affine_node` |
| store, 64-bit sign-extending (`7a`) | 31 | `*(u64 *)(r3 +0) = 0`, `bpf_probe_read_compat` |
| store, 32-bit | 20 | `*(u32 *)(r0 +8) = r1`, `shmem_fill_super` |
| store, 8-bit | 7 | `*(u8 *)(r3 +0) = r4`, `pcpu_page_first_chunk` |
| store, 16-bit | 4 | `*(u16 *)(r0 +0) = r1`, `acpi_os_write_memory` |

A store and a load refuse at the same check, so the family is not about
reads: 138 of the 1,435 are writes.

## Did option A already run

Option A admits a probe-safe scalar read outside a field view
(`verifier.c:9477-9488`), so an earlier `relies on verifier option A` line
means the refuser had already looked at a field and given up there.

| | option A already on this insn | none |
|---|---:|---:|
| load | 200 | 1,097 |
| store | 28 | 110 |

The 200 option-A loads come from 200 distinct functions, one row each; they
are the downstream half of the 98 `beyond struct` rows recorded in
`scalar-address-shapes-20261118.md` (`tcx_uninstall` is one: an option-A read
yields `bpf_mprog_entry *` as a scalar, then `*(u64 *)(r2 +80) = 0` uses it as
an address).

## The 110 store rows with no option A

The base register was last written by:

| last write to the base | rows | example |
|---|---:|---|
| `bf` (64-bit register copy) | 44 | `bpf_probe_read_compat`: `*(u64 *)(r3 +0) = 0` |
| `79` (64-bit load) | 40 | `pci_msi_mask_irq`: `*(u32 *)(r3 +12) = r2` |
| no definition in the log (a function argument) | 10 | `shmem_fill_super` |
| `18` (32-bit arithmetic) | 8 | `__unmap_pmd_range` |
| `b7` (64-bit immediate) | 6 | `__initstub__kmod_amd_nb__..._init_amd_nbs5` |
| `61` (32-bit load), `71` (32-bit immediate) | 1 each | `__kmem_cache_free_bulk`, `kmalloc_nolock_noprof` |

None of these lost a pointer *inside* the function - a copy, a load or an
argument carries it. The register held a scalar because the value it was
loaded from (or passed in as) was already a scalar, so the store rows have the
same two owners as the loads: a constant address from the compiler, or a
field walk that refused and handed back `SCALAR_VALUE`.

## What this means for choosing a rule

The family splits at option A, not at load/store:

- **1,207 rows (1,097 loads + 110 stores) have no option A.** Their address
  never reached a field walk. 876 of them are the measured constant-address
  shape (`scalar-address-shapes-20261118.md`); the rest are the same shape
  with a different last write (`79` load, `bf` copy, argument). No verifier
  rule can separate an honest constant address from a fabricated one, so these
  wait for lowering.
- **228 rows (200 loads + 28 stores) already passed through option A.** The
  verifier itself decided the read was outside any field view and produced a
  scalar; the function then used that scalar as an address. A rule here is
  about what option A leaves behind, and 98 rows of beyond-struct lines name
  the types at fault.