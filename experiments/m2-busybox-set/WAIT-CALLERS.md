# Caller state above possible scheduling paths — 2026-10-07

**95 selected source callers: 66 have 275 calls with a known direct path to one of the sixteen scheduling APIs.** 10 directly name an API; 265 call a helper. Helper-call boundaries retain 2228 caller-local SSA occurrences, including 1683 pointers. These are possible source paths, not measured waits, restart certifications or complete subsystem closures.

## Selection and analysis

The read-only C++ LLVM18 pass `ebpfos-wait-caller-liveness` computes reverse direct-call reachability from the original sixteen scheduling API names, including aliases/casts and compiler suffixes. A breadth-first witness ends at the first API encountered; recursive cycles with a path to an API are retained with a finite witness. Cycles without a known path add no invented scheduling call. It does not traverse callback tables, indirect calls, assembly transfers or missing bodies.

Caller selection is the published pipe entries and ramfs/tmpfs/tty file-operation entries, plus the twenty switching-related source roots and four wait helpers. The larger construction/lifecycle entry sets are not fully scanned here. Each selected caller is scanned at every direct call whose callee has a known API path. Scheduling in error, allocation, logging or otherwise infeasible source paths is included; this syntactic overapproximation establishes neither actual suspension nor sleep permission.

The existing edge-aware backwards SSA fixed point records values used after each call; the future call result and current arguments stay separate. Dominating allocas are observations, not live memory or escape proofs. Opaque pointers and partial debug labels supply no object identity, bounds or relocation authority. Unknown targets can hide more waits; absence from this inventory cannot certify a caller nonblocking or safe to retire. No code/lowering, restart ABI, migration, admission or compiled drain/runtime is generated.

Requested but unavailable bodies: 0; available callers without a selected known-path call: 29. Of these, 18 contain local unresolved indirect calls or assembly; callees can hide additional unknowns. Names and every site/value/path remain in raw JSON. Counts below overlap; do not sum rows.

## Subsystem entry caller state

| Selected candidate | Requested entries | Callers with sites | Direct API sites | Helper sites | Helper SSA occurrences | Helper pointer occurrences |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| pipes | 33 | 24 | 4 | 70 | 376 | 300 |
| ramfs file operations | 8 | 4 | 0 | 17 | 193 | 169 |
| tmpfs file operations | 11 | 6 | 0 | 29 | 327 | 276 |
| tty line discipline + console write | 25 | 22 | 3 | 85 | 744 | 576 |

## Concrete pipe callers

| Caller | Callee | Known direct path to API | Caller SSA / pointers | Future result used | Dominating allocas |
| --- | --- | --- | ---: | --- | ---: |
| `free_pipe_info` | `free_uid` / 26 | `free_uid` → `kmem_cache_free` → `slab_free` → `free_to_partial_list` → `free_slab` → `__free_slab` → `__free_frozen_pages` → `bad_page` → `add_taint` → `panic` → `vpanic` → `console_unblank` → `__pr_flush` → `schedule_timeout_uninterruptible` | 1 / 1 | False | 0 |
| `free_pipe_info` | `__free_frozen_pages` / 101 | `__free_frozen_pages` → `bad_page` → `add_taint` → `panic` → `vpanic` → `console_unblank` → `__pr_flush` → `schedule_timeout_uninterruptible` | 2 / 1 | False | 0 |
| `free_pipe_info` | `kfree` / 107 | `kfree` → `free_large_kmalloc` → `__free_frozen_pages` → `bad_page` → `add_taint` → `panic` → `vpanic` → `console_unblank` → `__pr_flush` → `schedule_timeout_uninterruptible` | 1 / 1 | False | 0 |
| `free_pipe_info` | `kfree` / 108 | `kfree` → `free_large_kmalloc` → `__free_frozen_pages` → `bad_page` → `add_taint` → `panic` → `vpanic` → `console_unblank` → `__pr_flush` → `schedule_timeout_uninterruptible` | 0 / 0 | False | 0 |
| `anon_pipe_read` | `__mutex_lock_slowpath` / 64 | `__mutex_lock_slowpath` → `__mutex_lock` → `schedule` | 7 / 5 | False | 1 |
| `anon_pipe_read` | `__mutex_lock_slowpath` / 425 | `__mutex_lock_slowpath` → `__mutex_lock` → `schedule` | 20 / 17 | False | 1 |
| `anon_pipe_read` | `kill_fasync` / 490 | `kill_fasync` → `send_sigio` → `send_sigio_to_task` → `do_send_sig_info` → `send_signal_locked` → `__send_signal_locked` → `do_dec_rlimit_put_ucounts` → `put_ucounts` → `kvfree_call_rcu` → `synchronize_rcu` → `synchronize_rcu_expedited` → `schedule` | 1 / 0 | False | 1 |
| `anon_pipe_write` | `__mutex_lock_slowpath` / 66 | `__mutex_lock_slowpath` → `__mutex_lock` → `schedule` | 8 / 6 | False | 1 |
| `anon_pipe_write` | `do_send_sig_info` / 90 | `do_send_sig_info` → `send_signal_locked` → `__send_signal_locked` → `do_dec_rlimit_put_ucounts` → `put_ucounts` → `kvfree_call_rcu` → `synchronize_rcu` → `synchronize_rcu_expedited` → `schedule` | 2 / 1 | False | 1 |
| `anon_pipe_write` | `do_send_sig_info` / 208 | `do_send_sig_info` → `send_signal_locked` → `__send_signal_locked` → `do_dec_rlimit_put_ucounts` → `put_ucounts` → `kvfree_call_rcu` → `synchronize_rcu` → `synchronize_rcu_expedited` → `schedule` | 5 / 1 | False | 1 |
| `anon_pipe_write` | `__alloc_frozen_pages_noprof` / 268 | `__alloc_frozen_pages_noprof` → `__alloc_pages_slowpath` → `schedule_timeout_uninterruptible` | 29 / 23 | True | 1 |
| `anon_pipe_write` | `anon_pipe_put_page` / 311 | `anon_pipe_put_page` → `__folio_put` → `__free_frozen_pages` → `bad_page` → `add_taint` → `panic` → `vpanic` → `console_unblank` → `__pr_flush` → `schedule_timeout_uninterruptible` | 5 / 1 | False | 1 |
| `anon_pipe_write` | `kill_fasync` / 438 | `kill_fasync` → `send_sigio` → `send_sigio_to_task` → `do_send_sig_info` → `send_signal_locked` → `__send_signal_locked` → `do_dec_rlimit_put_ucounts` → `put_ucounts` → `kvfree_call_rcu` → `synchronize_rcu` → `synchronize_rcu_expedited` → `schedule` | 26 / 23 | False | 1 |
| `anon_pipe_write` | `__mutex_lock_slowpath` / 571 | `__mutex_lock_slowpath` → `__mutex_lock` → `schedule` | 26 / 23 | False | 1 |
| `anon_pipe_write` | `kill_fasync` / 663 | `kill_fasync` → `send_sigio` → `send_sigio_to_task` → `do_send_sig_info` → `send_signal_locked` → `__send_signal_locked` → `do_dec_rlimit_put_ucounts` → `put_ucounts` → `kvfree_call_rcu` → `synchronize_rcu` → `synchronize_rcu_expedited` → `schedule` | 4 / 1 | False | 1 |
| `pipe_release` | `__mutex_lock_slowpath` / 47 | `__mutex_lock_slowpath` → `__mutex_lock` → `schedule` | 4 / 3 | False | 0 |
| `pipe_release` | `kill_fasync` / 89 | `kill_fasync` → `send_sigio` → `send_sigio_to_task` → `do_send_sig_info` → `send_signal_locked` → `__send_signal_locked` → `do_dec_rlimit_put_ucounts` → `put_ucounts` → `kvfree_call_rcu` → `synchronize_rcu` → `synchronize_rcu_expedited` → `schedule` | 3 / 2 | False | 0 |
| `pipe_release` | `kill_fasync` / 91 | `kill_fasync` → `send_sigio` → `send_sigio_to_task` → `do_send_sig_info` → `send_signal_locked` → `__send_signal_locked` → `do_dec_rlimit_put_ucounts` → `put_ucounts` → `kvfree_call_rcu` → `synchronize_rcu` → `synchronize_rcu_expedited` → `schedule` | 3 / 2 | False | 0 |
| `pipe_release` | `put_pipe_info` / 132 | `put_pipe_info` → `free_pipe_info` → `__free_frozen_pages` → `bad_page` → `add_taint` → `panic` → `vpanic` → `console_unblank` → `__pr_flush` → `schedule_timeout_uninterruptible` | 0 / 0 | False | 0 |
| `pipe_wait_readable` | `__mutex_lock_slowpath` / 182 | `__mutex_lock_slowpath` → `__mutex_lock` → `schedule` | 0 / 0 | False | 1 |
| `pipe_wait_writable` | `__mutex_lock_slowpath` / 199 | `__mutex_lock_slowpath` → `__mutex_lock` → `schedule` | 0 / 0 | False | 1 |
| `pipe_resize_ring` | `__kmalloc_noprof` / 32 | `__kmalloc_noprof` → `__kmalloc_large_node_noprof` → `___kmalloc_large_node` → `__alloc_frozen_pages_noprof` → `__alloc_pages_slowpath` → `schedule_timeout_uninterruptible` | 2 / 1 | True | 0 |
| `pipe_resize_ring` | `kfree` / 59 | `kfree` → `free_large_kmalloc` → `__free_frozen_pages` → `bad_page` → `add_taint` → `panic` → `vpanic` → `console_unblank` → `__pr_flush` → `schedule_timeout_uninterruptible` | 0 / 0 | False | 0 |
| `pipe_resize_ring` | `kfree` / 110 | `kfree` → `free_large_kmalloc` → `__free_frozen_pages` → `bad_page` → `add_taint` → `panic` → `vpanic` → `console_unblank` → `__pr_flush` → `schedule_timeout_uninterruptible` | 9 / 7 | False | 0 |

## Switching obligation and evidence

Caller frames above a helper can still contain old code/layout assumptions while that helper waits. Draining only the named scheduling frame does not discharge those obligations. A restart design needs source progress and effect semantics through the entire relevant stack, then verified continuations in actual entry contexts. Arbitrarily restarting a pipe entry from zero can duplicate completed work; SSA liveness alone supplies no correct restart transformation.

275 retained witness paths are cross-checked against the saved original C++ source graph. Nineteen focused host controls cover the original CFG liveness plus nested helper state/results, aliases, recursive witnesses, unknown targets and selection scope. Fixture bitcode is unchanged. A canonical direct-only rerun is compared with the prior archived JSON to retain the 200-site/183-function baseline. Canonical input hash is unchanged. These checks are analysis diagnostics, not KVM execution or switching proof.

Headline, closure-wide idiom coverage, candidate recommendation and partition counts remain unchanged; complete subsystem admissions / concurrent switches: **0 / 0**. [STATUS.md](STATUS.md), [direct wait census](WAIT-CONTINUATIONS.md), [switching design](../../docs/idioms/component-switching.md).

Reproduction:

```sh
python3 -m unittest discover -s experiments/m2-busybox-set -p test_wait_liveness.py -v
python3 experiments/m2-busybox-set/wait_callers.py \
  --out results/m2-wait-callers-20261007
```

Raw: `results/m2-wait-callers-20261007.tar.gz`, including all local values, witness paths, selected names and analysis logs. Every archive payload is read back and hash-checked before expanded own output is removed. Python only orchestrates LLVM and reads JSON; no source/IR text parsing or product generation.
