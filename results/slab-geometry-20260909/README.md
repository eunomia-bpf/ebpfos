# Frozen slab pool geometry repair

Actual runtime generation and byte validation passed. This is initialization
correctness evidence, not a successful BusyBox execution, verifier admission,
or a proof of allocator lifetime/concurrency correctness. The runtime remains
`execution_ready=0`; the outstanding scalar cache-pointer admission failure
is not repaired by this change.

The previous flat `object_base + i * stride` enumeration placed non-power-of-two
objects across independently tagged page boundaries. Large objects also lacked
compound tails; slab counters, cache order/reciprocal metadata and node/barn
roots were uninitialized. The repaired generator allocates complete minimum-order
folios, enumerates page-local slots, and partitions every slot among four CPU
sheaves. All seeded slots are in use from SLUB's perspective, so no hidden free
objects or synthetic partial-slab capacity is required. Constructor self-list
initialization uses the same slot enumeration.

Pool capacity increases from 8,480 to 11,624 objects across 39 caches; pool pages
increase from 688 to 800. There are 768 folios and 32 compound tail pages.
The complete runtime is 24,617,792 bytes, within the original 25,165,824-byte
reservation, and the allocator arena remains 8 MiB. All 11,624 object addresses,
156 per-CPU sheaves, 32 tail-to-head relationships, slab counters and frozen
refcounts, reciprocal object indexes, node/barn empty lists and 140 constructor
objects were decoded and checked against compiled DWARF layouts and source
formulas by `verify_bytes.py`. Five focused tests and the existing runtime
regression passed. `actual-bytes.json` retains layouts, capacities and exact
compiler/generator/runtime identity evidence.

Source contracts used:

- `kernel/mm/slub.c`: `allocate_slab` sets `objects=oo_objects(oo)`;
  `__free_slab` uses `free_frozen_pages`; `calculate_sizes` sets reciprocal
  size, order and `__GFP_COMP`. Sheaf objects have already been allocated from
  their underlying slabs. Full slabs do not need partial-list membership.
- `kernel/mm/internal.h`: `prep_compound_head` and `prep_compound_tail` initialize
  order, mapcounts, mapping poison and compound head relationships.
- `kernel/include/linux/page-flags.h`: the actual configuration does not enable
  `CONFIG_HUGETLB_PAGE_OPTIMIZE_VMEMMAP`, so tails encode `head | 1`. The generic
  initializer and focused tests also cover the mask representation.
- `kernel/lib/math/reciprocal_div.c`: reciprocal size calculation is reproduced
  exactly, then independently checked against integer division for every slot.

Empty node/barn state is instantiated to eliminate NULL metadata roots; refill,
free, exhaustion and cross-CPU workload execution are not claimed tested here.
No Linux, verifier, authentication, scheduler or pointer-retag changes are made.
The first generation caught a local variable shadowing error; its failure is
preserved at `/tmp/slab-geometry-first-failure.log`. After repairing the variable,
the successful generation was rerun from the recorded source without mutation.

See `commands.txt`, `runtime.log`, `tests.txt`, `byte-validation.txt` and
`actual-bytes.json` for commands and raw positive evidence. CPU1 request
integration evidence is recorded separately in `request.log` by the root session.
