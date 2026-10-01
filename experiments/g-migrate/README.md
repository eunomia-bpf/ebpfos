# G: generated state migration

`tools/componentizer/migrate/gen.c` reads kernel BTF and emits field descriptors
for the selected owned types. It also reads the BPF arch BTF emitted from Z's
object files. Native and arena offsets and sizes are separate: in the tested
build, native `wqh.lock` and `rd_wait.lock` are 4 bytes while Z's arena locks
are 8-byte handles. The generator emits the E2 quiesce set alongside the
schema. The generic `graph.c` walker exports into a caller-owned arena region
and imports into detached native objects. It copies scalars, relocates owned
arrays, turns foreign pointers and locks into handles, and rebuilds empty
list heads. It handles repeated base pointers and cycles within 32 owned
allocations. `rules.tsv` supplies array cardinality and marks
`pipe_buffer.private` zero-only because that integer can carry ops-specific
pointer data. These are declarative ownership facts, not per-object marshalling
code.

Run `sh experiments/g-migrate/run-kvm.sh`. The script snapshots the pinned
kernel image/BTF and Z's BPF arch `eventfd.o` and `pipe.o`; override their
paths with `G_IMAGE`, `G_EVENTFD_ARCH_OBJ`, and `G_PIPE_ARCH_OBJ`. It generates
schemas, builds an out-of-tree oracle module, and boots a real four-vCPU KVM
guest. The oracle pins a live eventfd file and pipe file, exports/imports
their private state, compares generated scalar and foreign-reference fields,
then userspace reads the original eventfd count and buffered pipe bytes. It
also exercises `brd_device`'s generated xarray representation on a synthetic
device with two real pages. The brd schema comes from BTF generated from the
module's DWARF; no live brd device takeover is claimed.

The latest passing raw run is
`results/g-migrate-20261001T095626Z/`: eventfd count 12, pipe payload 13
bytes, equal abstract state for both, and a synthetic two-page brd xarray
round trip. The raw directory includes both BTF inputs, generated schemas,
quiesce output, module build log, and full guest log. The guest
booted Linux 7.1.8+ on four vCPUs; `G_GUEST_EXIT status=0` and QEMU exit 1
are the success markers.

This is an isolated snapshot oracle, not a live routing cutover. E2's
eventfd/pipe quiesce proposal still lacks complete external-reference and
waiter/callback lifetime evidence. The generated brd quiesce output explicitly
blocks cutover because E2 has no brd evidence. The test handle table borrows
foreign references while the source is pinned; a real L1 handle service must
hold the referenced page, ops, file, and lock lifetimes across export/import.
Wait registrations are not rebound. Arena compat safety is isolation, not
verification.
