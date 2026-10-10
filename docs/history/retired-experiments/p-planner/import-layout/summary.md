# Native import direct aggregate layout comparison (2026-10-02)

The same-build object DWARF contains full direct pointee layouts for the
planner's imported `bio`, `page`, and `net_device` pointers. `pahole` prints
identical size, member type, offset, and bitfield layout from consumer and
provider objects for **5/5 aggregate pointer pairs** across brd, pipe and
dummy. One `u64 *` pair has a typedef rather than an aggregate layout; two
`const void *` pairs have no pointee layout to compare. The per-pair report
and original `pahole` dumps are in `results/p-import-layout-20261002/`.

The comparison checks the direct aggregate's printed layout. It does not
recursively compare structures reached through pointer members, establish
pointer provenance or lifetime, or make a provider callable by BPF. A fixture
with `struct widget` containing `int` on one side and `long` on the other was
reported as a layout mismatch. This static audit did not run a guest. The
planner cut and crossing counts are unchanged.
