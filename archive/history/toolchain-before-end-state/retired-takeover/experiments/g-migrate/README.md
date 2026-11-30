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

Run `sh archive/experiments/g-migrate/run-kvm.sh`. The script snapshots the pinned
kernel image/BTF and Z's BPF arch `eventfd.o` and `pipe.o`; override their
paths with `G_IMAGE`, `G_EVENTFD_ARCH_OBJ`, and `G_PIPE_ARCH_OBJ`. It generates
schemas, builds an out-of-tree oracle module, and boots a real four-vCPU KVM
guest. The oracle pins a live eventfd file and pipe file, exports/imports
their private state, compares generated scalar and foreign-reference fields,
then userspace reads the original eventfd count and buffered pipe bytes. It
also exercises `brd_device`'s generated xarray representation on a synthetic
device with two real pages. The brd schema comes from BTF generated from the
module's DWARF; no live brd device takeover is claimed.

The graph writer takes an absolute BPF arena origin; owned pointers and
xarray links are relocated to that origin. An origin of zero preserves the
detached format. The passing relocated round trip is
`results/g-migrate-20261001T115427Z/`: eventfd root offset 4104, pipe root
offset 8200 and brd root offset 12296. Import resolves all three back to
equal abstract state. The raw run uses an isolated kernel output directory
to avoid concurrent build races (`G_BUILD=/workspaces/repository/.build/g-migrate-kernel`).
`G_QUIESCE=1 sh archive/experiments/g-migrate/run-kvm.sh` additionally exercises
the per-handle route gate in a four-vCPU KVM guest. The passing run is
`results/g-migrate-20261001T115427Z/`: an eventfd reader sleeps at zero;
a pipe writer sleeps behind 65,536 buffered bytes. The route converts each
blocking iterator call to a nonblocking attempt, parks it on W's persistent
kernel wait object outside the gate, and bridges native poll-queue wakes into
that wait object. Quiesce drains the gate, then the generator round-trips
each live state. An injected `gm_import` allocation fault leaves the native
object in place; resume wakes the parked calls. The reader gets count one,
and the writer's byte follows all 65,536 original bytes. `G_GUEST_EXIT
status=0` and QEMU exit 1 are the success markers.

Kernel `cc4d44200` also makes W's wait imports return `-EAGAIN` in a routed
component iterator's nonblocking attempt. The route can then release its
gate and park on the same wait object. This path built in
`results/g-migrate-kernel-nowait-build-20261001.log`; the KVM run above
exercises the native route, so compiled-provider wait execution is pending.

`G_ARENA=1 G_QUIESCE=1 G_BUILD=.build/g-migrate-kernel sh
archive/experiments/g-migrate/run-kvm.sh` exercises staging into the live BPF arena.
The diagnostic module exports both live graphs while their route gates are
closed. `live_arena.c` creates Z-compatible `arena` and `z_component_roots`
maps, writes each relocated blob through the arena mmap, installs the absolute
root offsets, and unmaps before admission. A separately loaded BPF probe uses
Z's root-map lookup and upstream arena cast to digest both roots. In
`results/g-migrate-20261001T120059Z/`, the BPF digest equals the exporter
digest (`3765760256`); native eventfd and pipe data remain readable after
resume. This proves the mapped bytes are visible to a stock-verifier BPF
program. The probe is diagnostic and does not serve file operations.

The export control FD pins the donor file and holds its temporary foreign
handle table until `G_RELEASE` or close. A live provider must keep that
session until retirement and resolve foreign references through typed L1
effects. The arena mmap is closed before provider admission because the
exclusive state lease rejects user mappings. A provider loader should reuse
both staged map FDs, publish its admitted roles, switch the gated route, and
resume. On an import or publication failure, it should retain native routing,
discard the candidate maps and release the export session.

The arena oracle accepts an optional loader via `G_CUTOVER_HOST_BIN` and
`G_CUTOVER_TARGET=eventfd|pipe|both`. It copies the loader into the guest and
passes, in order, the target, arena FD, roots FD, eventfd FD, both pipe FDs,
both export-control FDs, and both absolute root offsets. The loader must
reuse the staged map FDs, admit and publish the requested roles, and return
zero only after publication. The parent then switches the gated routes,
resumes them, checks eventfd count and pipe bytes through the provider, and
exercises new read/write calls without native fallback. It keeps donor
sessions until routed FDs close. On a loader failure, it resumes native and
discards the candidate maps. Reverse migration from a mutated provider to
native is not implemented; the success path closes the routed FDs instead of
switching stale native state back in.

The failure path ran in four-vCPU KVM with an injected loader exit 42 for
eventfd (`results/g-migrate-20261001T120910Z/`) and pipe
(`results/g-migrate-20261001T120928Z/`). Both retained the native data after
abort. The provider-success path is wired but has not executed because Z's
eventfd and pipe providers are not yet loadable.

`sh archive/experiments/g-migrate/run-char-smoke.sh` reuses M3's source-derived
`drivers/char/mem.c` provider as the stateless publication oracle. In
`results/g-migrate-m3-cutover-20261001T120431Z/m3/guest.log`, all three
character devices pass M3's admission, publish, gated switch and return to
native. A second live `/dev/null` FD holds its route gate while a deliberately
invalid replacement publication fails with `EINVAL`; the already published
component still serves read/write with zero native entries, then the route
returns to native. This is a failed-candidate rollback smoke test.

The stateful eventfd/pipe runs test quiesce, abort, wakeup and live arena
visibility; they do not publish a compiled provider. Z's latest committed
status records `OPEN_FAIL -95` on the generated eventfd ELF, so the provider
cutover oracle remains open. The bridge shares W's kernel-side wait object,
but W's generated component wait path has not executed in this scenario.
External file/inode references stay native; the test handle table borrows
other foreign references while the source is pinned. A live provider must pin
those referenced page, ops and lock lifetimes across export/import. The brd
quiesce output blocks cutover because E2 has no brd evidence. Arena compat
safety is isolation, not verification.
