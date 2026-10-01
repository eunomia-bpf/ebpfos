# Implementation TODO

The one current TODO. Keep it short: outcome, oracle, owner, status. Evidence
goes under `results/<run>/` (not tracked) and is summarized here in one line.
Architecture: [`design.md`](design.md).

## Priority

1. Demo 1: BusyBox keeps its pipe fds while the pipe goes Linux → clean V1 →
   V2 → faulting V3 rolled back (E3 + R).
2. BusyBox object closure (main target): `busybox sh -c 'echo EBPFOS | cat;
   cat /hello'` runs while every pipe, tmpfs regular file and console/tty write
   path it touches is served by an eBPF component behind the generic
   `file_operations` route; measured `D_L = 0` for those classes; one live hot
   swap and one faulting rollback during the run. Lower crossings (page
   allocation, UART driver) stay Linux and are reported. Owners: E3 (pipe +
   integration + `D_L` counting), E2 (tmpfs file), T (tty).
3. First automatically componentized compat components taking over live:
   `fs/eventfd.c` (Z, hot-swapped to C's clean eventfd), `brd` (M1), `dummy`
   (M2).

Modules are a second componentization track: their imports are exported
kernel symbols (`nm -u`) and their exports are registered ops tables, so the
boundary is explicit. Shared kernel build: `.build/kernel-x86_64`
(`scripts/build-kernel-image.sh`, minimal KVM config, ~4 min clean).

## Lanes (2026-10-01)

| Lane | Owner | Paths owned | Outcome | Oracle |
|---|---|---|---|---|
| K (done) | assistant | `kernel/`, `configs/` | Kernel delta reduced to the L1 substrate; detour verifier changes reverted forward | Kernel builds; component-call/package/epoch KVM tests pass on the reduced kernel; detour list empty |
| R | assistant | `runtime/`, `cmd/`, `contracts/`, kernel per-handle routing + quiesce (`kernel/kernel/ebpfos/`, incl. `fops_route_dispatch.c`) | L1 runtime API: handle registry, package admission, epoch publish, export/import, drain, rollback | KVM test: publish V1→V2 of a provider package, rollback on injected failure, no mixed-epoch call |
| E1 | assistant | `experiments/e1-carrier/` | Linux `fs/pipe.c` object class compiled to arena BPF with `may_goto`, loaded on the stock verifier | Complete blocker list with raw verifier logs; per-function pass/fail table |
| E2 | assistant | `components/clean/tmpfs-file/` (now); ownership analysis in `experiments/e2-ownership/`, `tools/ownership/` (paused) | Cross-subsystem access graph for pipe and tmpfs regular files | Table of struct fields × accessing functions × subsystems; count of crossings that must become handles |
| E3 | assistant | `experiments/e3-replace/`, generic `file_operations` interposition (generated route table, f_op swap); uses R's per-handle dispatch | BusyBox keeps open fds while the object implementation goes Linux → eBPF V1 → V2, faulting V3 rolls back | KVM run: same PID/FD/OFD/inode, no lost/duplicated op, zero post-cutover entries into retired code |
| C (stopped) | contributor | `components/clean/eventfd/` | Stopped: components are produced only by automatic compilation, not rewritten | Loads on the stock verifier; differential test vs Linux on the same operation traces |
| Z | assistant | `tools/componentizer/`, `experiments/z-componentizer/` | Componentizer prototype: in-Kbuild LLVM passes turn unmodified `fs/pipe.c` into an arena compat component using E2's boundary and E1's idioms | Generated pipe component loads on the stock verifier in KVM with no hand-written per-function shim |
| D | contributor | `tools/difftest/` | Reusable pipe differential tester (trace generator, Linux runner, component adapter, comparator) | Linux-vs-Linux zero divergence; a buggy adapter is caught |
| M1 | assistant | `experiments/modules/block/` | Module track: unmodified `brd`, then `null_blk`, through the arch port to a compat component; live takeover of its ops | dd/fs workload on /dev/ram0 keeps consistent data across component takeover and rollback |
| M2 | assistant | `experiments/modules/net/` | Module track: unmodified `dummy`, then `veth` | Traffic continues across takeover of `net_device_ops` and rollback |
| T | assistant | `components/clean/tty/` | Clean console/tty write-path component for the closure | `busybox echo` output via the component, Linux tty entries 0 after cutover, lossless V1→V2 swap |

Top-level `Makefile`, `README.md`, `AGENTS.md` and `docs/` belong to the
coordinator.

## Status

- 2026-10-01: successor route removed (see
  [`history/successor-retrospective.md`](history/successor-retrospective.md)).
  Old results archived outside the repo at /workspaces/ebpfos-archive/2026-10-01/.
  Lanes started: E1, E2, C, K, R, E3. E2 phase 1 done (`42373bb`): pipe has
  112 foreign field sites (mostly splice), shmem 169 core-object sites;
  automatic inventory works, automatic cutting needs alias/escape, op-table,
  lock and RCU analysis (phase 2 running).
- 2026-10-01: E1 phase 1 (`e5e181a`, upstream 7.1.8, real KVM): reduced
  arena `pipe_poll`/`pipe_release` load on the stock verifier; `anon_pipe_read`
  hits the 8193-jump sequence limit and `anon_pipe_write` a global function
  returning an arena pointer — both being retried with upstream idioms
  (global `__arg_arena` functions, scalar return + cast) plus real services.
- 2026-10-01: removed checks that protect no safety property (`648f44a`):
  admission provenance/certificate build gate, MVP terminal-bar contracts and
  checks, KOperation donor checks; kernel package signing removal is in lane K.
- 2026-10-01: `make kvm-test` rebuilt by R (`cdcade3`) and passing in real
  4-vCPU KVM on the reduced kernel: component call, transactional package
  admission, atomic epoch publish, no-op provider rejection.
- 2026-10-01: K done (`554d10e`, kernel `ef0680eb0`, see `configs/KERNEL-DELTA.md`):
  kernel delta is L1-only, unsigned admission, 1M upstream complexity limit;
  KVM component-call, two-role dispatch and provider probes pass. Lanes Z and
  D added; C moved to local-large.
- 2026-10-01: E1 phase 2 (`5628e1f`): all four reduced pipe bodies (poll,
  release, read, write) load on the stock upstream 7.1.8 verifier in KVM;
  ≤112 B stack, ≤4 call frames. 12 service kinds (lock/wait, user copy,
  wake/poll/fasync, signal, lifecycle) need typed L1 effects — E1 phase 3
  implements them as generic kfuncs.
- 2026-10-01: E2 phase 2 (`23b7ad4`, `238f877`): in-Kbuild LLVM ownership pass;
  322 crossing operations group into 7 transaction families; measured
  crossings per 4 KiB syscall in KVM: pipe write/read 2/1, tmpfs 11/6, splice
  24/33. Phase 3 scales the analysis to more object classes.
- 2026-10-01: R pinned per-handle executor-root routing (`f32927d`).
- 2026-10-01: E2 phase 3 (`7f18a72`, `c8d99c8`): 12 object classes (pipe,
  eventfd, timerfd, signalfd, epoll, anon inode, ramfs, shmem, secretmem, unix
  socket): 571 exact crossings → 36 transaction families, ops tables resolve,
  but only 15.6% of crossings have a candidate lock/RCU scope — synchronization
  and lifetime ownership, not structural boundaries, are the hard part of
  automatic componentization.
- 2026-10-01: kernel route source restored (`7dfec6199`) and per-handle
  executor routing landed (`b19450ad7`, pinned by R).
- 2026-10-01: Z: in-Kbuild inventory works; BPF codegen of x86 Kbuild IR is
  blocked by x86 inline asm/flags — moving to an `ebpf` arch port.
- 2026-10-01: D done (`5ac4556`): `tools/difftest/` pipe differential oracle
  (seeded trace generator, Linux reference adapter, C adapter table,
  byte-level comparator). Host: linux-vs-linux 0 divergences, buggy adapter
  caught at line 1; real KVM guest: guest-vs-host Linux logs 0 divergences.
  Traces reach EAGAIN/EPIPE/EBADF, partial reads/writes, POLLHUP/ERR/NVAL,
  writes 1..8192 B (> PIPE_BUF). Ready for lanes C/Z adapters.
