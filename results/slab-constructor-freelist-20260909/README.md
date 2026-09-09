# Constructor-preserving SLUB storage

The old runtime's offset0 freelist overwrites live constructor-established
payload. The repair uses Linux calculate_sizes()'s default constructor layout:
word-rounded inuse, an external freelist word, then aligned stride. Ordinary
caches use the middle word. All pool/sheaf/folio placement uses the new stride.

Six focused tests and the runtime regression pass. The generated image contains
11,628 objects in39 pools,772 folios/804 pages within the existing24 MiB physical
reservation. The shared byte decoder checks the actual image's slab metadata,
object locations and constructor lists. `source_freelist.py` compiles the four
unaltered upstream encode/decode/get/set helpers from pinned `kernel/mm/slub.c`
with narrow host type declarations and the current non-KASAN/non-hardened
profile. All144 initialized constructor objects preserve their payload over a
freelist write/read. The old image fails at radix-tree object1; that failed
execution remains uncommitted at `/tmp/slab-constructor-old-failure.txt`.

This is host source-helper execution and frozen-image correctness. It is not
allocator refill/concurrency verification, pointer provenance, KVM admission,
or BusyBox execution. The existing anon_vma/inode/sighand constructor
initialization gap remains open. The canonical program's scalar cache-pointer
admission failure remains open; there is no new successful KVM result.
