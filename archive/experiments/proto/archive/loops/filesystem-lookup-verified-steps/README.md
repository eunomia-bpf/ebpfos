# Preserve the link slot returned by filesystem lookup

## Question

Can the existing loop cut admit Linux's `find_filesystem`, preserving its
nested bounded string comparison and the address of the matching or terminal
list link? This returns a `struct file_system_type **`, not the node itself.
BusyBox's [executed trace](../../../../../../experiments/m2-busybox-set/canonical-executed.tsv)
records one exact event in `fs/filesystems.c`. Retained WK `212637Z` has a
compiled, unadmitted row and records a `loop_bound` rejection affecting
844 overlapping BusyBox paths. [priority.csv](priority.csv) retains both
observations; affected paths and executed events are different counts.
Existing prototype READMEs contained no measured filesystem-list lookup.

## Setup

Extract only this function and its actual `strncmp` body from canonical
LLVM 18.1.3 IR. C++ inlines the actual comparison and reuses the unchanged
[generic loop cut](../integer-parser-verified-steps/shape.cpp). No new
KOperation, native registration, product rule or state encoding is introduced.
Python builds, runs the guests and reports results; LLVM and libbpf work is C++.

Separate four-vCPU, 1-GiB KVM guests execute native and compiled forms on
419 private lists. Cases cover 0–256 nodes; first/middle/last/missing and
duplicate names; exact names versus prefixes; zero lengths and empty names;
query/name aliases; every byte 1–255; strings through 2,048 bytes; and
embedded-NUL diagnostics with different bytes at the requested final index.
Two UINT_MAX-length controls use an empty list or an immediate byte mismatch,
without a giant scan. NULL queries occur only where no query byte is read.

The native original retains its list accesses and actual comparison body.
Its source global is bound to a private list head; an observation clone records
reads and must match the original and an independent name/slot model. The
compiled read adapter consumes the same private bytes at normalized addresses.
Configured nodes are 64 bytes, with name at 0 and next at 48. Both source
inputs and the returned slot's current pointer value are checked.

## Result

| Form | Admission / processed instructions | Comparisons | Pending returns |
|---|---|---:|---:|
| Uncut | infinite loop at instruction 37; 239 processed | unrun | unrun |
| One step per entry | admitted; 304 processed | 419 | 24,320 |
| Sixteen steps per entry | admitted; 367 processed | 419 | 1,398 |

Both steps have independent named global checks; the sixteen-call group also
verifies independently. The limit stays at 1,000,000 instructions. Accepted
forms use 220/283 final BPF slots and 1,195/1,480 JIT bytes. All **838
comparisons and 114,422 ordered reads** match separate native execution,
with zero errors. All 419 original and observation calls match the name/slot
model. Source bytes, result sentinels at every pending prefix, and full records
after completed or invalid-phase re-entry remain correct. The first build,
both guests and extraction pass; the uncut refusal is retained.

The single-step phase counts equal independently parsed native traces:
**3,510 list backedges and 20,810 string backedges**. Maximum pending returns
are 4,095/255; there is no source iteration cap. The diagnostic map is
921,632 bytes, mostly input and trace storage, not the continuation size.

## Exact compiler shape for U

Cut only these taken backedges after source effects and PHI predecessor stores:

- Source block `17`, `find_filesystem.bb.4`, computes `p = &node->next`
  and loads the next node. Its non-NULL edge to source block `7`,
  `find_filesystem.bb.2`, returns pending with **phase 1**. A NULL next node
  completes with that terminal link slot. Phase 1 starts the next node's name
  comparison with the saved node and preceding link slot; it does not reread
  the list head or revisit the previous node.
- Inlined `strncmp` source block `14`, `linux_filesystem_strncmp.bb.3.i`,
  advances both byte cursors and subtracts one from the remaining count.
  Its equal, nonzero-byte and remaining-nonzero edge to `.preheader`,
  `linux_filesystem_strncmp.bb.1.i`, returns pending with **phase 2**.
  Phase 2 reads the next byte pair using the advanced cursors and remaining
  count, retaining the enclosing node, link slot and original name pointer.
  It does not reload the node's name or restart comparison from byte zero.

The unchanged record is **31 cells / 248 bytes**. Cells 0/1 supply query
pointer and the low 32 bits of unsigned length; cells 2/3 are unused; 4 is
phase and 5 is result. Cells 6–30 are the existing full-width demotions of
cross-block values and PHIs: captured query and length, zero-extended bound,
current node and link slot, original name pointer, comparison cursors and
remaining count, byte values, comparison result and exit values. The generic
cut also demotes cross-block uses of the loads introduced by PHI demotion so
that resuming the inner header does not require traversing the outer header.
Pointers in this diagnostic record are encoded private addresses; the
representation is unchanged and is not a product typed-pointer contract.

Phase 0 captures the request and enters the original head load. Comparison
success still performs the source's `name[len]` read: an equal prefix or equal
NUL pair alone is insufficient. A match returns the preceding link slot;
empty lists return the head's address; a miss returns the last next-field
address. No source list stores are added. Pending returns 0 without storing
the result; completion stores the link-slot address, sets phase 3 and returns
1. Already complete returns 1; NULL/invalid phase returns 2. The sixteen-step
entry uses sixteen finite ordinary calls, stopping early on completion.

## What it teaches

A cut inside a nested comparison must retain both the current node and the
address of the link that led to it. Replacing this answer by the node pointer
loses the source's update location. A prefix match must still test the exact
requested name index, even when comparison ended at an earlier NUL. These
finite private-fixture observations leave typed live filesystem objects,
list-lock ownership, concurrent registration, lifetime and compiled re-entry
open. No whole-image admission gain, live mount operation or timing is claimed.

[Short analysis](analysis.md), [measurements](measurements.csv),
[comparisons](cases.csv), [native controls](native.csv),
[boundaries](boundaries.csv), [selection](priority.csv), [attempt](attempts.csv).
Compressed raw: `results/proto-filesystem-lookup-verified-steps-20261013-01/`.
Actual existing image: Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63,
GCC 13.3.0/binutils 2.42, SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
LLVM 18.1.3/BPF `v3`; this dirty image differs from pristine upstream and
current WK's image. No verifier/JIT or budget change is made. Canonical
IR, BTF and image are read in place; expanded derived work is removed.

```sh
python3 experiments/proto/archive/loops/filesystem-lookup-verified-steps/run.py --out results/<fresh-run>
python3 experiments/proto/archive/loops/filesystem-lookup-verified-steps/extract.py --raw results/<fresh-run>
```

The runner defaults to the small retained preflight unit. Alternatively
provide `--source results/<retained-run>/source.bc.gz`. It records WK and
BusyBox selection before compilation; `--wk-archive` chooses the retained
completed table. Extraction uses that run's `selection.json.gz`.
