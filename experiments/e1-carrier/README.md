# E1: upstream arena carrier feasibility for Linux pipes

## Scope and identity

This is a **feasibility harness**, not the automatic componentizer. `extract.py` copies selected function bodies from `kernel/fs/pipe.c`, uses regex type substitution for arena pointers, adds casts after loads, outlines the read loop body into a tagged global BPF function, and inserts the upstream `may_goto`/`cond_break` encoding. `pipe_shim.h` supplies reduced types and diagnostic service stubs. This does **not** preserve full Linux semantics or cover pipe construction, FIFO open, watch queues, splice, or the complete destruction and external-call closure. The four entrypoints and listed ring helpers are the measured scope.

The final admission run is `results/e1-phase2-final2-20261001/guest.log` (untracked); service probes are in `results/e1-phase2-service-probes2-20261001/guest.log`. Both used a real KVM guest, 4 vCPUs, 3072 MiB RAM, with the **stock upstream Linux 7.1.8 verifier** from `https://cdn.kernel.org/pub/linux/kernel/v7.x/linux-7.1.8.tar.xz`. Tar SHA-256: `ff01dcb449279d5b4cfccdb01fee639cf5ff1803f1749a77844dd33915422c49`; image SHA-256: `a37a323d57d4440f7b0a674541203878cc3d936717d1fda524a1cbfc2991e8b9`; guest: `KERNEL 7.1.8 #1 SMP PREEMPT Thu Oct  1 07:43:39 UTC 2026`. Compiler: Ubuntu clang 18.1.3, `-target bpf -O2 -g`; guest loader: libbpf 1.3.0. Upstream and pinned `fs/pipe.c` match SHA-256 `5f676fe4c7900ee436172b057e88f486307785bf9096ee2c2e8bda2ca9e8ecf7`. Raw directories contain generated C, objects, config, and logs. The older `.build/kernel-a673b1cc7-*` image has verifier detours; its diagnostic log is **invalid for E1**.

## Function results

| Linux body and included helpers | Stock verifier result | Raw evidence |
|---|---|---|
| `pipe_poll` | **Pass**, 122 processed insns | final `guest.log:203–212` |
| `pipe_release`, `put_pipe_info` | **Pass**, 264 processed insns with arena-local pipe/page free | final `guest.log:214–223` |
| `anon_pipe_read`, `pipe_readable`, `pipe_update_tail`, `anon_pipe_buf_release`, anonymous page get/put | **Pass**, 584 processed insns after outlining the loop step into tagged global functions | final `guest.log:225–234` |
| `anon_pipe_write`, `pipe_writable`, `is_packetized`, anonymous page get/put | **Pass**, 4159 processed insns with a static allocator helper | final `guest.log:236–245` |

These are verifier-load results for reduced, stubbed bodies, not pipe execution or semantic equivalence. Arena-SFI provides **isolation, not verification**: arena contents and pointers remain untyped to the verifier, and silent fault behavior can mask errors.

## Classified blockers and excerpts

The phase 1 read/write admission oracle exposed these stock-verifier blockers; phase 2 used ordinary source codegen changes, without changing the verifier or hiding bytecode structure.

| Run | Read blocker | Write blocker | Raw log |
|---|---|---|---|
| 1 | Arena pointer returned by allocation treated as scalar without the Clang 18 fallback cast | Same | `results/e1-upstream-20261001/guest.log` |
| 2 | Arena argument to local subprogram lacked `arg:arena` BTF tag | Same | `results/e1-upstream-cast-20261001/guest.log` |
| 3 | `may_goto` loop still exceeds jump-sequence analysis | Arena pointer return from local subprogram unsupported | `results/e1-upstream-tags2-20261001/guest.log` |

The first two were harness annotation problems corrected using upstream's `BPF_ADDR_SPACE_CAST` instruction and `arg:arena` tag. The remaining raw failures are:

```text
The sequence of 8193 jumps is too complex.
processed 185370 insns (limit 1000000) max_states_per_insn 65 total_states 8224 peak_states 1705 mark_read 0
```

```text
Global function e1_alloc_page() return value not void or scalar. Only those are supported.
Caller passes invalid args into func#5 ('e1_alloc_page')
processed 291 insns (limit 1000000) max_states_per_insn 0 total_states 21 peak_states 21 mark_read 0
```

The read load returned `-28`; the write load returned `-22`. Prior excerpts include `R9 invalid mem access 'scalar'` in run 1 and `R1 type=arena expected=fp; Caller passes invalid args into func#1 ('e1_mutex_lock')` in run 2. Tagging arena arguments, outlining the read loop body, and making the allocator helper static resolved these admission blockers. The `may_goto`/`cond_break` loop remains visible in the generated BPF; no verifier budget, semantics, or kernel source was changed.

| Requested class | Observation |
|---|---|
| 512-byte stack | No stack-limit rejection. Final object uses at most 64 B/read subprogram and 88 B/write subprogram by `r10` offset scan. |
| Eight call frames | No call-depth rejection. Final object has at most four read frames and two write frames along BPF-to-BPF calls. |
| Complexity | Original read reached the 8193-jump sequence limit; outlined final read passes at 584 processed insns, and write at 4159. |
| Unsupported instruction or atomic | Clang 18 BPF backend cannot select atomic load/fetch-sub on the arena page refcount (raw compiler logs below). |
| Arena | Explicit casts are needed after pointer loads; arena pointer return from a global helper is rejected. Direct `bpf_copy_from_user` into an arena pointer and `bpf_res_spin_lock` on an arena lock are rejected. |
| Locking | A map-value `bpf_res_spin_lock` works, but the pipe mutex and arena lock have no demonstrated stock equivalent. |
| Program-type restrictions | Syscall `bpf_probe_write_user` and socket/syscall `bpf_send_signal` are rejected; neither supplies the needed pipe effect here. |

For the final read/write objects, scanning the compiled BPF `r10` accesses and BPF-to-BPF call relocations in `results/e1-phase2-final2-20261001/{read,write}.objdump.txt` gives these **static object** figures (not a verifier-reported stack peak):

| Entry | Largest frame | Longest call chain | Largest summed frames on a call chain | Verifier complexity |
|---|---:|---:|---:|---|
| Read | 64 B (`e1_read_step`) | 4 frames (`e1_pipe_read → e1_read_step → pipe_update_tail → e1_put_page`) | 112 B | 584 processed, max states/insn 3, total 48, peak 48 |
| Write | 88 B (`e1_pipe_write`) | 2 frames | 88 B | 4159 processed, max states/insn 9, total 198, peak 224 |

## Service boundary inventory

The source adaptation names **18 operations at the component boundary**: mutex lock/unlock (2), poll registration (1), wakeup (1), async notification (1), spin lock/unlock (2), pipe destruction (1), page allocation/refcount/put (3), buffer release/confirm (2), iterator copy in/out (2), wait (1), signal pending (1), and signal delivery (1). They are operation kinds, not measured runtime crossing counts. The guest resolves the real upstream `bpf_arena_alloc_pages` and `bpf_arena_free_pages` kfuncs. The final harness handles six kinds locally or partly locally: page allocation/count/put, one-page pipe destruction, and anonymous buffer release/confirm. **Twelve kinds remain diagnostic no-op or fixed-return stubs**, listed below; a real component would need typed runtime imports or a different host integration for them.

| Operation kind | Current evidence and needed boundary |
|---|---|
| Page alloc/count/put; anonymous buffer release/confirm | Arena allocation/free load on stock 7.1.8. The source `anon_pipe_buf_release` is used; anonymous confirm returns success locally. Refcount decrement is non-atomic and needs a working component lock. Clang 18.1.3 failed to select atomic load and fetch-sub on arena state: `Cannot select: ... AtomicLoad ... addrspace 1` and `Cannot select: ... AtomicLoadSub`. Raw compiler logs: `results/e1-phase2-page-service-20261001/write.clang.log`, `results/e1-phase2-page-volatile-20261001/write.clang.log`. |
| Pipe destruction | Local code frees ring pages, a one-page buffer allocation, temporary pages, and the pipe arena page; the Linux user accounting, UID and watch-queue effects are outside this reduced scope. It is not a complete `free_pipe_info` implementation. |
| Spin lock/unlock (2), mutex lock/unlock (2) | Stock `bpf_res_spin_lock`/unlock load on a map value (26 processed insns), but the arena-pointer variant fails `arg#0 doesn't point to map value or allocated object`. A map-value spin lock does not implement a Linux sleeping mutex or preserve all state inside one arena. L1 needs an arena-capable lock and a sleep/wait contract. |
| Iterator copy in/out (2) | In a syscall program, `bpf_copy_from_user` into a stack buffer loads (6 insns); into an arena pointer fails `R1 type=arena expected=fp, pkt, pkt_meta, map_key, map_value, mem, ringbuf_mem, buf, trusted_ptr_, ctx`. `bpf_probe_write_user` fails `program of this type cannot use helper bpf_probe_write_user#36`. Full `iov_iter` copy and the return/partial-copy semantics need a typed L1 service or an explicitly staged implementation; the stub does neither. |
| Poll registration, wakeup, async notification, wait (4) | No upstream arena-aware pipe waitqueue/poll/fasync equivalent was demonstrated. These remain typed L1 runtime crossings. |
| Signal pending and delivery (2) | Pending check remains a stub. `bpf_send_signal` in socket and syscall write variants fails `program of this type cannot use helper bpf_send_signal#109`; signal delivery needs a typed host crossing. |

The service probe log is `results/e1-phase2-service-probes2-20261001/guest.log`: stack user-copy PASS, user-write FAIL, arena user-copy FAIL, map lock PASS, arena lock FAIL, socket signal FAIL. A syscall write variant also rejected signal delivery in `results/e1-phase2-signal-syscall-20261001/guest.log`. These probes establish only the named helper and argument restrictions on this kernel/program type.

## Verdict

**The stock 7.1.8 verifier admits the reduced pipe read/write control flow, but a whole semantic pipe compat component is not yet viable on stock eBPF alone.** Both phase 1 admission blockers were harness codegen choices. Stack, call depth and complexity are comfortably below their limits after outlining. The decisive remaining gaps are the Linux service boundary: arena locking and sleeping waits, iterator copy in both directions, wake/poll/fasync, signal effects, and out-of-scope object accounting/lifecycle. No single verifier change addresses these; the minimal upstreamable direction is a small set of typed, policy-free L1 runtime imports for effects that cannot be expressed through stock helpers, especially arena-aware lock/wait and iterator/user-copy services. Their exact interface and safety contract require a real implementation and KVM semantic test before claiming viability. The arena supplies **isolation, not verification**. `mm/shmem.c` was not attempted because the pipe object still has these unresolved semantic crossings.

## Phase 3: L1 effect service prototype

The L1 kernel now has a generic, handle-keyed service object in `kernel/kernel/ebpfos/services.c`, with a native route API in `include/linux/ebpfos_services.h`. It adds **13 typed kfuncs**: lock/unlock (2), wait sequence/wait/wake/poll (4), bounded iterator copy in/out (2), signal pending/delivery (2), fasync notification (1), and logical handle ref get/put (2). Native attach/detach, scope, poll, and fasync registration functions bind effects to a live route. This is 529 lines of kernel C (including a 74-line conditional KUnit block) plus a 28-line header; the non-KUnit kernel object has 3,998 bytes of `.text`, 200 bytes of data, and 64 bytes of BSS (`results/e1-services-kvm-20261001/production-size-final.txt`). The services contain no pipe-specific code. `SERVICES.md` gives the route call contract.

`l1_effects.h` is a **harness-only** adapter. It maps the former lock, wait, wake, poll, fasync, signal and iterator-copy stand-ins to those imports. Copy stages eight bytes at a time through an initialized BPF stack word; it never passes an arena offset to a kernel copy routine. The source's void lock/wake/fasync/signal calls have no way to report a service error; the adapter assumes the native route established a valid scope and still needs a generated error path for semantic equivalence. The separate single-handle entry below supplies persistent arena state. It is not a componentizer output.

The baseline harness still passes unchanged on stock upstream 7.1.8 (`results/e1-phase3-baseline-final-20261001/guest.log`) and on a 7.1.8-based L1 KVM image (`results/e1-services-kvm-20261001/baseline/guest.log`). In this historical phase 3 diagnostic, the ordinary loader rejected four effects-mode objects at the then-current admitted-component kfunc filter (`results/e1-services-kvm-20261001/effects-diagnostic-final2/guest.log`). The later admitted provider and differential run are reported below.

The service KUnit suite ran in a real four-vCPU, 3072 MiB KVM guest: two tests passed with zero failures (`results/e1-services-kvm-20261001/kunit-guest/guest.log:416–423`). They exercise exact-handle scope checks, lock/unlock and leaked-lock cleanup, wait sequence/wake, logical refcount underflow, and iterator copy through a kernel-vector iterator. They do not execute a pipe component or user-buffer copy. R's newer route (`3edb90a78`) uses the live iterator scope and resolves the earlier frame-copy conflict.

Kernel `7cdde962e` exposes `ebpfos_effect_kfunc_allowed(u32 btf_id)`
through `include/linux/ebpfos_services.h`. It checks membership in the
13-service BTF ID set and returns false when eBPFOS is disabled. The service
registration filter still restricts these imports to admitted, sleepable
syscall components.
The production and KUnit service objects compile with this interface
(`results/e1-service-allowlist-20261001/{build,kunit-object-final}.log`).
The membership KUnit assertion passed in a real KVM guest after R renamed
the set `ebpfos_l1_services` (`results/e1-admitted-l1-20261001/guest.log`,
2/2 service tests).

The effects-mode read/write entries now use the canonical 304-byte
`ebpfos_component_call_frame` layout: they validate the method and lengths,
read the requested byte count from the eight-byte input, translate the route's
nonblocking flag, and return the operation status plus an eight-byte moved
count. Static size/offset assertions match the native ABI. These entries
still construct fresh synthetic pipe state on every call, so the change is
ABI wiring rather than a semantic pipe implementation. Both effects-mode
objects compile (`results/e1-canonical-frame-20261001/`), and the four
diagnostic baseline objects still load on stock 7.1.8 in KVM
(`results/e1-canonical-frame-stock-20261001/guest.log`).

`run.sh` can make an admitted-load diagnostic with
`E1_USE_L1_EFFECTS=1 E1_COMPONENT=1` and
`E1_KERNEL_IMAGE`/`E1_KERNEL_CONFIG` pointing at the L1 build. It activates
the existing component-call test policy once in the guest and sets the
sleepable component load flags for each object. This tests verifier admission;
it does not publish a provider package or invoke the pipe route. The selected
kernel config is copied beside the raw guest log.

The first such diagnostic used the L1 kernel
`7.1.8-00119-ge5f1ed9f621a-dirty`, image SHA-256
`6117d66a38c6a2567f8b88ba5b9f3cde7168f016a6a73322b95a1732e5a5f002`,
4 vCPUs and 3072 MiB. Raw output, config and the unrelated dirty route diff
are in `results/e1-admitted-l1-20261001/`. Policy activation passed, but
all four effects-mode objects returned `-EINVAL` **before** a verifier log:

```text
POLICY_ACTIVATE_PASS
PROGRAM e1_pipe_read FAIL fd=-2
LOAD_RESULT -22
VERIFIER_LOG_BEGIN

VERIFIER_LOG_END
```

The L1 `bpf_prog_load` precheck rejects `prog_btf_fd`, function/line BTF
records and related metadata for component programs
(`kernel/kernel/bpf/syscall.c:2942–2952`). The E1 objects contain BTF and
global `arg:arena` tags, required by the upstream verifier for their
outlined arena helpers. This source-level match explains the pre-verifier
`-EINVAL`; the raw load log does not identify which field triggered
the predicate. The allowed L1 effect IDs therefore have not yet been tested
with the pipe object. The object also calls upstream
`bpf_arena_alloc_pages`/`bpf_arena_free_pages`, which are absent from R's
13-ID provider allowlist in that historical build. Kernel `4943fb9f8`
accepts ordinary component BTF and delegates upstream kfunc decisions to
the stock program-type registry. In a second real KVM run (4 vCPUs, 3072 MiB,
`7.1.8-00120-g3edb90a787f8-dirty`, image SHA-256
`ab18ef05b34ac25342a08affb3f66455c4a23f0353a86d0fb0e8be054bc8381b`),
all four objects reached the verifier and stopped before instruction analysis:

```text
eBPFOS component state requires one exact ordinary ARRAY map
processed 0 insns (limit 1000000) max_states_per_insn 0 total_states 0 peak_states 0 mark_read 0
```

The raw log and build config are in
`results/e1-admission-fix-kvm-20261001/`. That historical L1 rule came from
the old attestation design; state hashes and frozen maps do not protect
component isolation. Kernel `80a2c5e38` replaces it with an exclusive map
lease, including arenas. The lease excludes other BPF programs, active user
writes and all user mappings, and rejects new user writes and mappings while
the provider owns the map. Atomic package publication remains separate.

The next E1 entry, `entry_component.c`, combines the extracted Linux
`anon_pipe_read` and `anon_pipe_write` bodies. It initializes a ring once
for one object handle, keeps the pipe root at the arena's fixed first page,
and allocates per-call wrappers inside that arena. This is a
single-handle feasibility prototype, not a general componentizer output;
poll, release, object migration and Linux pipe construction remain outside
it. Clang 18.1.3 compiled the combined object
(`results/e1-persistent-20261001/component.o`).

The host libbpf 1.3 loader could not relocate `.addr_space.1` globals
(`results/e1-persistent-kvm-20261001/guest.log`). Pinned libbpf resolves
those relocations, but maps every arena into userspace before loading its
program, which conflicts with the exclusive lease. The current harness
precreates the arena and asks libbpf to reuse its FD, avoiding that mapping;
the fixed first page replaces the arena globals. These are loader and source
codegen choices, not verifier changes.

In a real 4-vCPU, 3072 MiB KVM guest, the combined persistent entry now
**loads** on the pinned 7.1.8 verifier with L1 services and lease admission:
`results/e1-lease-20261001/persistent-final-load/guest.log`. The image reports
`7.1.8-00136-g80a2c5e38b73-dirty`, SHA-256
`9c6ca2972e0a66721a068e8a0308d0066bf1ec6a07eda4d9cc2906bd2eda65b3`.
The program has 5,706 processed instructions, max states/insn 10, 396 total
states, 372 peak states; the verifier's stack summary is
`0+64+0+72+0+40+0+0+0+0+0+0+0+104+40+0+0` bytes across its functions.
A user `mmap` of the leased arena at its configured address fails with
`EBUSY` (errno 16). `make kvm-test` passed all four KVM suites on this image
(`results/e1-lease-20261001/kvm-test-20261001T101643Z/`).

This was a verifier load before the routed execution below. The entry
initializes an empty pipe object in its arena; transfer of a live Linux pipe
remains outside this harness. Arena-SFI gives isolation, not verification.

## First routed execution

`results/e1-lease-20261001/execute-count-fix/guest.log` is a real KVM run
on the same image. `execute.c` creates a fresh arena, loads and seals the
provider, publishes its admission through the privileged L1 root ioctl,
routes both ends of a new Linux pipe, and sends `hello` through the routed
write and read calls. Both return 5 and the read returns `hello`. This is a
five-byte smoke test of persistent read/write state, not a full differential
trace or live-state migration. A prior run returned `EPROTO` because the
harness's synthetic `iov_iter.count` did not decrease after the native copy
service consumed bytes (`results/e1-lease-20261001/execute-smoke/guest.log`);
`l1_effects.h` now keeps those counts consistent. Poll, close/release,
blocking waits and buffer wraparound remained untested in this smoke run.

## Routed Linux differential

`run-difftest.sh` compiles one admitted provider from the extracted Linux
`anon_pipe_read`, `anon_pipe_write`, `pipe_poll`, `pipe_release` and ring helper
bodies. The E1 adapter seals and publishes it, then routes both FDs of a new
pipe through the generic L1 file-ops route. The arena's fixed first page
holds the pipe across calls. The route provides scoped file flags and typed
effects; poll and release run the extracted source bodies. The harness still
constructs an **empty** pipe by hand and supports one handle only. It is
neither the automatic componentizer nor live-state migration.

In a real 4-vCPU, 3072 MiB KVM guest, the 100-operation seed-7 trace produced
byte-identical logs for a real Linux pipe and the component **inside the same
guest**: `results/e1-lease-20261001/diff-100-guest/guest.log` reports
`E1_LINUX_RC=0`, `E1_PROVIDER_LOAD_PASS insns=1279` and `E1_DIFF_RC=0`. Its
`root/bin/trace.txt` has 100 operations including 8192-byte writes, reads,
poll, closing both ends, and operations after close; exact image/object/trace
SHA-256s are adjacent. A focused EOF trace also passes after initializing
Linux's `r_counter`/`w_counter` to one:
`results/e1-lease-20261001/diff-edge-guest/guest.log` reports
`E1_LINUX_RC=0`, `E1_PROVIDER_LOAD_PASS insns=1279` and `E1_DIFF_RC=0`. The 12-operation
trace first exposed poll readiness `0x4` versus Linux `0x5` when poll was
still native (`results/e1-lease-20261001/diff-short2/guest.log`); routing the
extracted poll body resolved it. The final five-byte routed smoke passes at
`results/e1-lease-20261001/smoke-extended/guest.log`.

These runs used the 7.1.8-based L1 guest image
`7.1.8-00136-g80a2c5e38b73-dirty`, SHA-256
`9c6ca2972e0a66721a068e8a0308d0066bf1ec6a07eda4d9cc2906bd2eda65b3`.
The `-dirty` suffix records concurrent uncommitted kernel changes in the
shared build; the source commit containing the lease is `80a2c5e38`. The
stock upstream 7.1.8 result above is the carrier/verifier feasibility
measurement; these L1 runs test typed services and semantic replay. The
first EOF and long traces match, but this bounded test does not establish
general pipe equivalence. In particular, live-state import, multiple
handles, FIFO open, packet/watch-queue modes and exhaustive concurrency
remain outside the experiment. Arena-SFI is isolation, not verification.

## Reproduction

The follow-on handle-scoped IRQ-safe scalar service for lane Z is documented
in `LOCKED_SECTION.md`. Its KVM KUnit and BPF admission evidence is separate
from the pipe differential result above.

From repo root, download upstream `linux-7.1.8.tar.xz` into `.build/e1-upstream/`, extract it as `.build/e1-upstream/linux-7.1.8/`, and verify the SHA-256 above. Build an x86_64 config with `CONFIG_BPF=y`, `CONFIG_BPF_SYSCALL=y`, `CONFIG_BPF_JIT=y`, `CONFIG_DEBUG_INFO_BTF=y`, `CONFIG_PROC_FS=y`, `CONFIG_SYSFS=y`, serial console and initrd in `.build/e1-upstream/build/`, using `nice make -j6 bzImage vmlinux`. The measured config is in the result directory. Then run `experiments/e1-carrier/run.sh`; it compiles the BPF objects, packages the loader, boots KVM, and writes raw output to `results/e1-<timestamp>/`.
