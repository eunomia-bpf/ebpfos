# g-migrate-m3-cutover-20261001T120431Z.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/g-migrate-m3-cutover-20261001T120431Z.tar.gz`. Run date 2026-10-01T12:04:31Z (name); workstream G; stored allocation 11,800,576 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/g-migrate/README.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/g-migrate/README.md):

> `sh experiments/g-migrate/run-char-smoke.sh` reuses M3's source-derived
> `drivers/char/mem.c` provider as the stateless publication oracle. In
> `results/g-migrate-m3-cutover-20261001T120431Z/m3/guest.log`, all three
> character devices pass M3's admission, publish, gated switch and return to
> native. A second live `/dev/null` FD holds its route gate while a deliberately
> invalid replacement publication fails with `EINVAL`; the already published
> component still serves read/write with zero native entries, then the route
> returns to native. This is a failed-candidate rollback smoke test.

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/g-migrate/STATUS.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/g-migrate/STATUS.md):

> - BTF generates native/BPF-arch layouts for eventfd, pipe and brd; graph
>   export/import covers scalar, owned arrays, foreign/lock handles, linkage
>   and brd xarray entries. E2 quiesce text blocks brd cutover explicitly.
> - Kernel `7b2ad1908` adds an opt-in per-handle wait bridge to routed iterators.
>   Native eventfd/pipe waits park on W's persistent kernel wait object outside
>   R's gate, allowing quiesce to drain before export. File/inode refs stay native.
> - Kernel `cc4d44200` returns `-EAGAIN` from W waits in routed component
>   nonblocking attempts, so a compiled call can release the gate before sleep.
>   This path builds; compiled-provider execution remains pending.
> - Graph offsets now include a caller-supplied absolute arena origin, matching
>   Z's handle-to-offset root map; owned and xarray links relocate with it.
> - Live staging now exports under the route gate into Z-compatible arena and
>   root maps, then unmaps before admission. A diagnostic BPF probe reads both
>   roots through the stock verifier and matches the exported digest.
> - Raw: `results/g-migrate-20261001T115427Z/` — real 4-vCPU KVM, blocked
>   eventfd reader and blocked pipe writer; gate drain, equal detached state,
>   injected `gm_import` allocation failure, native abort and successful wake.
>   Eventfd root=4104, pipe root=8200, brd root=12296. Pipe's 65,536 buffered
>   bytes precede the blocked writer's byte.
> - Raw: `results/g-migrate-20261001T120059Z/` — real 4-vCPU KVM, live
>   eventfd/pipe arena roots 4104/69640, BPF/export digest 3765760256,
>   native state still intact after resume.
> - Raw: `results/g-migrate-m3-cutover-20261001T120431Z/m3/` — M3's unchanged
>   `mem.c` provider takes over null/zero/full; a failed replacement publish
>   leaves a gated null FD on the compiled provider, then it returns to native.
>   Four-vCPU KVM, stock verifier.
> - Optional Z loader path stages both maps, publishes under the gate, then
>   switches and checks component I/O; loader failure aborts to native in KVM:
>   `results/g-migrate-20261001T120910Z/` (eventfd), `...T120928Z/` (pipe).
> - Limit: eventfd/pipe still have native-route quiesce/abort, not provider cutover.
>   Z's committed status has eventfd ELF `OPEN_FAIL -95`; W's generated wait
>   path is untested here. Foreign handles remain in the export control session
>   and need typed L1 resolution across provider retirement. External eventfd
>   signalers and pipe callbacks can still mutate native state outside the route.
>   Arena compat safety is isolation, not verification.
> - Next: connect Z's loadable provider to the optional loader command and run
>   the success path; retain donor sessions through provider retirement.

Recorded command/input/tool observations:

- `g-migrate-m3-cutover-20261001T120431Z/m3/guest.log`: [    0.000000] Linux version 7.1.8-00151-g3b78781ef84c-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #42 SMP PREEMPT_DYNAMIC Thu Oct  1 11:53:31 UTC 2026
- `g-migrate-m3-cutover-20261001T120431Z/m3/command.txt`: image=/workspaces/repository/.build/g-migrate-kernel/arch/x86/boot/bzImage
- `g-migrate-m3-cutover-20261001T120431Z/m3/command.txt`: build=/workspaces/repository/.build/g-migrate-kernel

Observed results (source statements, including failed attempts):

- `g-migrate-m3-cutover-20261001T120431Z/m3/qemu-exit-code.txt`: 1
- `g-migrate-m3-cutover-20261001T120431Z/m3/guest.log`: [    0.000000] Command line: console=ttyS0 init=/init panic=-1
- `g-migrate-m3-cutover-20261001T120431Z/m3/guest.log`: M3_FAULT_FALLBACK_PASS name=null linux_entries=6
- `g-migrate-m3-cutover-20261001T120431Z/m3/guest.log`: M3_STOCK_VERIFIER_PASS provider_fd=6
- `g-migrate-m3-cutover-20261001T120431Z/m3/guest.log`: M3_SOURCE_TAKEOVER_PASS name=null
- `g-migrate-m3-cutover-20261001T120431Z/m3/guest.log`: M3_FAULT_FALLBACK_PASS name=zero linux_entries=6
- `g-migrate-m3-cutover-20261001T120431Z/m3/guest.log`: M3_SOURCE_TAKEOVER_PASS name=zero
- `g-migrate-m3-cutover-20261001T120431Z/m3/guest.log`: M3_FAULT_FALLBACK_PASS name=full linux_entries=6
- `g-migrate-m3-cutover-20261001T120431Z/m3/guest.log`: M3_STOCK_VERIFIER_PASS provider_fd=10
- `g-migrate-m3-cutover-20261001T120431Z/m3/guest.log`: M3_SOURCE_TAKEOVER_PASS name=full
- `g-migrate-m3-cutover-20261001T120431Z/m3/guest.log`: M3_CHAR_NATIVE_PASS
- `g-migrate-m3-cutover-20261001T120431Z/m3/guest.log`: G_CHAR_PUBLISH_ROLLBACK_PASS fault_errno=22 compiled_survived=1 native_return=1

The extract contains 34 observation/field/table rows from 0 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 2,137 regular files and read 11 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

CSV extracts: [g-migrate-m3-cutover-20261001T120431Z.tar.gz.key-001.csv](g-migrate-m3-cutover-20261001T120431Z.tar.gz.key-001.csv).
