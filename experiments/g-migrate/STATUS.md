# Lane G status (2026-10-01)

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
- Raw: `results/g-migrate-20261001T115427Z/` — real 4-vCPU KVM, blocked
  eventfd reader and blocked pipe writer; gate drain, equal detached state,
  injected `gm_import` allocation failure, native abort and successful wake.
  Eventfd root=4104, pipe root=8200, brd root=12296. Pipe's 65,536 buffered
  bytes precede the blocked writer's byte.
- Limit: this is native-route quiesce/abort, not a compiled-provider cutover.
  Z's committed status has eventfd ELF `OPEN_FAIL -95`; W's generated wait
  path is untested here. Foreign reference pins and live arena import remain.
  Arena compat safety is isolation, not verification.
- Next: copy generated state into Z's per-handle BPF arena and run the oracle
  after Z/W produce a loadable provider; preserve the native state until
  import and compare-and-publish succeed.
