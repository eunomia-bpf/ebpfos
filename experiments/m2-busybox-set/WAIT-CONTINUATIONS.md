# Scheduling-call continuation census — 2026-10-07

**200 selected direct-call sites in 183 original IR functions; 1423 live-across SSA occurrences, including 1128 pointers.** These are continuation obligations to investigate, not certified restart points. At census time closure admission was 63/21,462; see [STATUS.md](STATUS.md) for the current join. Complete subsystems and concurrent KVM switches remain zero.

## Scope and algorithm

`wait_liveness.cpp` is a read-only LLVM18 pass on the saved canonical `20261006-2d3e88d9f/linked-ir.bc`. It selects sixteen explicitly declared scheduling primitive names, resolving aliases/casts and retaining compiler suffixes in the output. Selection does not establish sleep permission, a wait predicate or actual suspension. Calls to `__schedule` and preemption paths are counted separately from task/timeout APIs.

Backward SSA liveness reaches a finite fixed point over the CFG. Instruction results kill their prior definition; operands generate uses; PHI inputs belong to their predecessor edges. At a selected call, the report records live-after local SSA values except that call's result, which does not exist before it returns. Call arguments and a used return value are recorded separately. These sets include syntactic uses on every CFG path, without infeasible-path pruning or semantic dead-code reasoning.

Constants/globals are not caller-local SSA values. Dominating allocas are listed separately: dominance does not establish live memory, lifetime, escape or an allocation that must be migrated. Debug names are partial location labels; an opaque pointer type is not a BTF object type, bounds, ownership or a relocatable handle. Tail-call markers are LLVM hints, not a guarantee that an old frame is gone.

No transitive/indirect suspension proof, live object graph, stack-byte liveness, register-frame ABI, lock/IRQ permission, pending event/effect inventory, progress abstraction, migration, waiter release or drain certificate is inferred. Absence from this selected inventory cannot establish a nonblocking function. The pass produces no executable code and changes no lowering or runtime.

The [selected-caller follow-up](WAIT-CALLERS.md) now records local SSA at
helper calls with known direct paths to these APIs, including caller frames
above a scheduling function. It does not resolve indirect/assembly paths or
establish that any source path actually suspends. The original direct-only
canonical JSON is unchanged.

## Whole canonical IR

| Selected callee | Static call sites |
| --- | ---: |
| `__schedule` | 8 |
| `io_schedule_timeout` | 1 |
| `preempt_schedule_irq` | 1 |
| `schedule` | 125 |
| `schedule_hrtimeout_range_clock` | 6 |
| `schedule_preempt_disabled` | 1 |
| `schedule_timeout` | 28 |
| `schedule_timeout_interruptible` | 4 |
| `schedule_timeout_killable` | 2 |
| `schedule_timeout_uninterruptible` | 24 |

174 sites have local values live across the call; 171 have live pointers. 52 use the scheduling call's result after return. 134 sites have 193 dominating alloca occurrences. A value/allocation appearing at two sites counts twice; these are neither unique objects nor measured runtime waits. Reachability/invoke/tail markers: 0/0/78.

## BusyBox candidate envelopes

Membership comes from the published callback envelopes plus known MC-observed dependencies in the prior milestone archive. All seven configured candidates have the same selected-site membership before and after that MC supplement. These sets overlap heavily and remain incomplete; do not sum them or call them complete subsystem closures. Eventfd is not configured.

| Candidate | Functions with selected calls | Sites | Live SSA occurrences | Pointer occurrences | Sites with dominating allocas |
| --- | ---: | ---: | ---: | ---: | ---: |
| pipes | 45 | 54 | 500 | 346 | 47 |
| ramfs file operations | 31 | 40 | 391 | 252 | 35 |
| tmpfs file operations | 32 | 41 | 395 | 256 | 36 |
| tty line discipline + console write | 47 | 57 | 499 | 346 | 46 |
| ramfs construction + lifecycle | 43 | 52 | 482 | 329 | 45 |
| tmpfs construction + lifecycle | 45 | 54 | 502 | 349 | 47 |
| tty + console construction + lifecycle | 60 | 71 | 598 | 423 | 57 |
| eventfd | N/A | N/A | N/A | N/A | N/A |

## Entry examples and progress obligations

| Original function | Selected API / instruction ordinal | Live SSA / pointers | Dominating allocas | Partial debug labels on live values |
| --- | --- | ---: | ---: | --- |
| `wait_for_common` | `schedule_timeout` / 137 | 13 / 10 | 1 | `addr`, `head`, `new`, `next`, `p`, `pscr_ret__`, `q`, `set`, `state`, `state_value`, `ti`, `tsk`, `wait`, `x` |
| `shmem_falloc_wait` | `schedule` / 181 | 4 / 4 | 1 | `fpin`, `lock`, `shmem_falloc_waitq`, `shmem_fault_wait` |
| `anon_pipe_read` | `schedule` / 353 | 20 / 17 | 1 | `__new`, `__old`, `__ptr`, `__wq_entry`, `curr`, `i`, `list`, `lock`, `new`, `pfo_val__`, `pipe`, `pscr_ret__`, `to`, `total_len`, `v`, `wake_writer`, `wq_entry`, `wq_head` |
| `anon_pipe_write` | `schedule` / 507 | 26 / 23 | 1 | `__new`, `__old`, `__ptr`, `__wq_entry`, `addr`, `curr`, `from`, `i`, `iocb`, `list`, `lock`, `new`, `p`, `pfo_val__`, `pipe`, `pscr_ret__`, `ret`, `ti`, `tsk`, `v`, `wq_entry` |
| `pipe_wait_readable` | `schedule` / 116 | 6 / 6 | 1 | `__ptr`, `__wq_entry`, `lock`, `pipe`, `v`, `wq_entry` |
| `pipe_wait_writable` | `schedule` / 127 | 7 / 7 | 1 | `__ptr`, `__wq_entry`, `lock`, `pipe`, `v`, `wq_entry` |
| `tty_open` | `schedule` / 420 | 10 / 6 | 1 | `device`, `file`, `filp`, `index`, `inode`, `saved_flags` |
| `tty_open` | `schedule` / 505 | 10 / 6 | 1 | `device`, `file`, `filp`, `index`, `inode`, `saved_flags` |

Per-value IDs, IR types, partial debug labels, call arguments, used results and alloca lists for all 183 observed functions remain in `wait-liveness.json`. A pipe restart design must retain already consumed/published progress and pending input, preserve pointed-to iterator and wait-registration state, and account for callers parked above these frames. Restarting the entry from zero is not justified by these sets. Likewise the timeout result is future state, not a value available before parking. No continuation has been generated or admitted here.

## Checks and evidence

Thirteen host regression controls check edge-specific PHIs, loop-carried progress, redefined dynamic loads, used call results, alias/clone selection, invoke paths, preemption classification, omitted indirect calls, and memory/SSA separation. The first canonical run exposed a null debug-location bug; the failure log is retained and the cleared-location control now passes. The fixture bitcode before and after the pass is byte-identical; the canonical input digest is unchanged. These checks are analysis diagnostics, not KVM execution or a switching proof.

Canonical IR SHA-256: `d391012a6ba403eb27fae7e187634b678f07a3567e3f0176e1e3df291d356fea`. Reproduction:

```sh
python3 -m unittest discover -s experiments/m2-busybox-set -p test_wait_liveness.py -v
python3 experiments/m2-busybox-set/wait_liveness.py \
  --out results/m2-wait-liveness-20261007 \
  --milestone-archive results/m2-bitmap-write-round-20261007.tar.gz
```

Raw: `results/m2-wait-liveness-20261007.tar.gz`, including all site/value records, source/fixture snapshots, tests, failed attempt and successful census logs. The archive is read back byte-for-byte before expanded results are removed. Removed product Python generators: 0/82 reappeared.
