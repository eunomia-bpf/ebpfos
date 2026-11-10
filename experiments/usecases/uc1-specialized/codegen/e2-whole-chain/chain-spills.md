# The chain's spill cost, derived properly: 35 stores to 136

## Three numbers, and why only the third is right

This directory has now quoted the read chain's extra stack stores as 76, then
26, and the chain's membership has been guessed twice. The cause both times
was a hand-written function list. The scripts now derive the chain from the
compiler's own record (`--entries .../package/entries.json`), and the answer
is different from either earlier figure:

| | Extra stores | Basis |
|---|---:|---|
| First reports | 76 | a list including `filemap_read`, which is not inlined here |
| After the membership check | 26 | the five chain functions that have their own symbol |
| **Derived from `entries.json`** | **101** | every inlined member the two images both define |

The third is the right one because 198 functions are inlined, 38 of them keep
a symbol in both images, and a chain's cost is the sum over all of them, not
over the five the first list happened to name.

## Where it sits

| Function | Instructions | Stack stores |
|---|---|---:|
| `iov_iter_zero` | 347 to 655 | 13 to 29 (+16) |
| `vfs_read` | 116 to 181 | 7 to 21 (+14) |
| `shmem_confirm_swap` | 39 to 53 | 1 to 11 (+10) |
| `shmem_get_folio_gfp` | 324 to 440 | 8 to 16 (+8) |
| `shmem_file_read_iter` | 150 to 194 | 5 to 13 (+8) |
| `inode_update_time` | 0 to 8 stores | (+8) |
| `bsearch` | 0 to 6 stores | (+6) |
| others | | (+31) |
| **Total** | | **35 to 136 (+101)** |

All five named functions are in the entry's inlined set. Nineteen of the
thirty-eight resolved functions gain stores; the rest are unchanged.

## What this changes in the earlier reasoning

- `chain-members.md`'s 26 was right about `filemap_read` (not a member) and
  wrong about the denominator: it summed five functions, and the chain has
  38 with symbols.
- `headroom.md`'s "a shorter inlined chain" is still the right direction, but
  the spill mass is spread: `iov_iter_zero` and `shmem_get_folio_gfp` matter
  as much as `vfs_read`, and `iov_iter_zero` alone doubles its instruction
  count.
- The mechanism is unchanged: these are BPF register-allocator spills, not
  frame pointers (`frames.md`) and not the optimization level
  (`os-probe.md`).

## What does not change

Every timing figure. The ratio, the transform's value, and the 7.6 ns per
call come from measured totals; the spill counts are the instruction-level
explanation of them, and their size was never an input to a measurement.

## The durable fix

`stackuse.py`, `dataloads.py` and `bodies.py` now take `--entries` and derive
the chain from the compiler's own reachability record. A list can still be
passed, but the derived one is what the reports should use, and the record is
the authority when the two disagree.

## Evidence

`TREE/inputs/usecases/specialization/specialized/package/entries.json` (the
198 inlined names) and the two images' symbol tables; `stackuse.py --entries`
produced the table.
