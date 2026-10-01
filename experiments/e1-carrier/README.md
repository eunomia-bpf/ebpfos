# E1: upstream arena carrier feasibility for Linux pipes

## Scope and identity

This is a **feasibility harness**, not the automatic componentizer. `extract.py` copies selected function bodies from `kernel/fs/pipe.c`, applies regex pointer annotations, adds arena pointer casts after loads, moves the anonymous pipe operations table into arena state, and inserts the upstream `may_goto` encoding at the top of the two unbounded loops. `pipe_shim.h` provides reduced types and diagnostic service stubs. It does **not** preserve full Linux semantics or cover pipe construction, FIFO open, all buffer operations, watch queues, splice, or the full `free_pipe_info` closure. The four entrypoints and listed ring helpers are the measured scope.

The authoritative run is `results/e1-upstream-tags2-20261001/guest.log` (untracked). It used a real KVM guest, 4 vCPUs, 3072 MiB RAM, upstream Linux **7.1.8** from `https://cdn.kernel.org/pub/linux/kernel/v7.x/linux-7.1.8.tar.xz`, tar SHA-256 `ff01dcb449279d5b4cfccdb01fee639cf5ff1803f1749a77844dd33915422c49`, image SHA-256 `a37a323d57d4440f7b0a674541203878cc3d936717d1fda524a1cbfc2991e8b9`. Guest identity: `KERNEL 7.1.8 #1 SMP PREEMPT Thu Oct  1 07:43:39 UTC 2026`. Compiler: Ubuntu clang 18.1.3, `-target bpf -O2 -g`; guest loader: libbpf 1.3.0. The upstream and pinned `fs/pipe.c` files have the same SHA-256, `5f676fe4c7900ee436172b057e88f486307785bf9096ee2c2e8bda2ca9e8ecf7`. The tarball, config, compiled objects, generated C, and raw logs are under that result directory. The older `.build/kernel-a673b1cc7-*` image has verifier detours; its diagnostic log is **invalid for E1**.

## Function results

| Linux body and included helpers | Stock verifier result | Raw evidence |
|---|---|---|
| `pipe_poll` | **Pass**, 122 processed insns | `guest.log:203–213` |
| `pipe_release`, `put_pipe_info` | **Pass**, 145 processed insns | `guest.log:214–224` |
| `anon_pipe_read`, `pipe_readable`, `pipe_update_tail`, anonymous page get/put/release | **Pass** after outlining the loop step into tagged global functions, 537 processed insns | `results/e1-phase2-read-outline-tags-20261001/guest.log:203–214` |
| `anon_pipe_write`, `pipe_writable`, anonymous page get/put, packet check | **Pass** after making arena allocator helper static, 3730 processed insns | `results/e1-phase2-write-static-20261001/guest.log:203–214` |

The pass results establish verifier admission of these reduced, stubbed bodies only. They are not evidence of pipe behavior. Arena-SFI provides **isolation, not verification**: arena contents and pointers remain untyped to the verifier, and silent fault behavior can mask errors.

## Classified blockers and excerpts

The phase 1 read/write admission oracle failed in three upstream runs with distinct blockers. The former stop rule was removed; phase 2 continues with upstream-supported source idioms.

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

The read load returned `-28`; the verifier log explicitly names the 8193-jump limit, so this is classified as verifier complexity rather than a claim of successful analysis. The write load returned `-22`. Prior raw excerpts include `R9 invalid mem access 'scalar'` in run 1 and `R1 type=arena expected=fp; Caller passes invalid args into func#1 ('e1_mutex_lock')` in run 2. No verifier budget, semantics, or kernel source was changed.

| Requested class | Observation |
|---|---|
| 512-byte stack | No stack-limit rejection reached; not a pass claim. |
| Eight call frames | No call-depth rejection reached; not a pass claim. |
| Complexity | Read fails at 8193 jumps despite one `may_goto` at the loop head. |
| Unsupported instruction or atomic | No such rejection observed in compiled entrypoints; code paths behind other blockers remain untested. |
| Arena | Explicit casts are needed after pointer loads from arena; arena pointer return from `e1_alloc_page` subprogram is rejected. |
| Locking | Lock and wake operations are typed no-op stand-ins; real lock semantics were not tested. |
| Import resolution | No non-arena service kfunc was resolved; all external services are diagnostic local stubs. |

## Service boundary inventory

The source adaptation names **18 service operations**: mutex lock/unlock (2), poll registration (1), wakeup (1), async notification (1), spin lock/unlock (2), pipe destruction (1), page allocation/refcount/put (3), buffer release/confirm (2), iterator copy in/out (2), wait (1), signal pending (1), and signal delivery (1). `e1_alloc_page` maps to `bpf_arena_alloc_pages`. Page count and put now use arena-local reference state and `bpf_arena_free_pages`; their non-atomic decrement requires the component lock, which is still a stub. The other 15 are typed diagnostic stand-ins, not working imports. The guest resolves two real upstream arena kfuncs, `bpf_arena_alloc_pages` and `bpf_arena_free_pages`, in the page-service variant (`results/e1-phase2-page-free-20261001/guest.log`). Clang 18.1.3 rejected atomic loads and fetch-sub in address space 1; raw compiler failures are in `results/e1-phase2-page-service-20261001/write.clang.log` and `results/e1-phase2-page-volatile-20261001/write.clang.log`. These crossings still need typed runtime services for a real component. The anonymous buffer operations table is moved into the arena but is not initialized to working callbacks; release/confirm are stubs.

## Verdict and next decision

**A whole pipe compat component is not yet demonstrated viable on stock eBPF 7.1.8.** The reduced poll, release, and write bodies load; read and write now load after source-level outlining and a static allocator helper, respectively. Semantic services remain diagnostic stubs. Both phase 1 blockers were harness codegen choices. There is no measured basis for a single minimal upstreamable kernel change: the earlier jump-sequence and arena-return failures were resolved in the harness, while real lock, copy, page, and wake semantics remain untested. Raising verifier limits or rewriting bytecode to conceal structure is excluded. Phase 2 will replace available service stubs and measure the full read/write load metrics.

## Reproduction

From repo root, download upstream `linux-7.1.8.tar.xz` into `.build/e1-upstream/`, extract it as `.build/e1-upstream/linux-7.1.8/`, and verify the SHA-256 above. Build an x86_64 config with `CONFIG_BPF=y`, `CONFIG_BPF_SYSCALL=y`, `CONFIG_BPF_JIT=y`, `CONFIG_DEBUG_INFO_BTF=y`, `CONFIG_PROC_FS=y`, `CONFIG_SYSFS=y`, serial console and initrd in `.build/e1-upstream/build/`, using `nice make -j6 bzImage vmlinux`. The measured config is in the result directory. Then run `experiments/e1-carrier/run.sh`; it compiles the BPF objects, packages the loader, boots KVM, and writes raw output to `results/e1-<timestamp>/`.
