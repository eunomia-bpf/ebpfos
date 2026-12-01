# Workstream G status (2026-10-01)

- BTF generates native/BPF-arch layouts for eventfd, pipe and brd; graph
  export/import covers scalar, owned arrays, foreign/lock handles, linkage
  and brd xarray entries. E2 quiesce text blocks brd cutover explicitly.
- Kernel `7b2ad1908` adds an opt-in per-handle wait bridge to routed iterators.
  Native eventfd/pipe waits park on W's persistent kernel wait object outside
  R's gate, allowing quiesce to drain before export. File/inode refs stay native.
- Kernel `cc4d44200` returns `-EAGAIN` from W waits in routed component
  nonblocking attempts, so a compiled call can release the gate before sleep.
  This path builds; compiled-provider execution remains pending.
- Graph offsets now include a caller-supplied absolute arena origin, matching
  Z's handle-to-offset root map; owned and xarray links relocate with it.
- Live staging now exports under the route gate into Z-compatible arena and
  root maps, then unmaps before admission. A diagnostic BPF probe reads both
  roots through the stock verifier and matches the exported digest.
- Raw: `results/g-migrate-20261001T115427Z/` — real 4-vCPU KVM, blocked
  eventfd reader and blocked pipe writer; gate drain, equal detached state,
  injected `gm_import` allocation failure, native abort and successful wake.
  Eventfd root=4104, pipe root=8200, brd root=12296. Pipe's 65,536 buffered
  bytes precede the blocked writer's byte.
- Raw: `results/g-migrate-20261001T120059Z/` — real 4-vCPU KVM, live
  eventfd/pipe arena roots 4104/69640, BPF/export digest 3765760256,
  native state still intact after resume.
- Raw: `results/g-migrate-m3-cutover-20261001T120431Z/m3/` — M3's unchanged
  `mem.c` provider takes over null/zero/full; a failed replacement publish
  leaves a gated null FD on the compiled provider, then it returns to native.
  Four-vCPU KVM, stock verifier.
- Optional Z loader path stages both maps, publishes under the gate, then
  switches and checks component I/O; loader failure aborts to native in KVM:
  `results/g-migrate-20261001T120910Z/` (eventfd), `...T120928Z/` (pipe).
- Limit: eventfd/pipe still have native-route quiesce/abort, not provider cutover.
  Z's committed status has eventfd ELF `OPEN_FAIL -95`; W's generated wait
  path is untested here. Foreign handles remain in the export control session
  and need typed L1 resolution across provider retirement. External eventfd
  signalers and pipe callbacks can still mutate native state outside the route.
  Arena compat safety is isolation, not verification.
- Next: connect Z's loadable provider to the optional loader command and run
  the success path; retain donor sessions through provider retirement.
