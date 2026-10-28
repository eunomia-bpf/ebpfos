# Effect-ledger catalog: paired registration operations in the BusyBox closure

Safe component switching requires every registration `M` performs to be compiled
from the kernel's paired register/unregister idiom into a recorded effect owned
by the version that made it, pointing at `M`'s published entries:
[`docs/design.md`](../../design.md:141-147) and
[`component-switching.md`](../../idioms/component-switching.md:219-225) ("Include ops-table
methods, callbacks, timers, work items, notifiers, IRQ handlers and sysfs
entries"). This file enumerates those pairs as they occur in the
minimal-BusyBox configuration: registering operation, concrete inverse, the
object field that stores the registered pointer, and call-site counts.

## Method and caveats

Inputs: canonical `2d3e88d9fb7725029ffa85e56a6374b204d77a57` (clang 18.1.3),
source/IR census in `results/m2-closure-census-20261006/` (`census.json`,
schema 2; `selection.txt` = 1,012 BusyBox-executed roots), the forward closure of
those roots (2,907 functions), and `vmlinux` BTF for offsets. Call counts are
direct calls; a call inside an inlined callee is counted only where the census
attributes it to the caller body. BTF offsets are byte offsets in `vmlinux`.

Terms:

* **register roots / sites** — distinct cohort (or closure) functions whose
  compiled body calls the operation / total direct call sites.
* **inverse** — `in closure` if a body inside the 2,907-function closure defines
  it; `outside closure` if defined in the module IR but not reached; `absent` if
  no body exists in the module IR.
* **storage** — the C object and member receiving the registered pointer or link.
* **pairable** — whether a cohort root calls an inverse for the same object;
  an inverse symbol existing elsewhere does not by itself return the object to
  its pre-registration state (component-switching.md:24-26).

Closure-admission caveat ([README.md](../../idioms/README.md:5-6,20-22)): BTF proves layout,
not allocation, lifetime, ownership, RCU protection, CPU instance or permission
to write. These are source/IR measurements — not closure admission counts and not
predicted gains. A listed pair is an idiom to compile, not a proved revertible
effect. For inlined helpers the cited `file:line` is the helper/macro body.

Roots/sites are given as **cohort** then **closure**; e.g. `2 / 2` then `7 / 7`.

## 1. Timers (`timer_list`)

Register path: `timer_init_key` / `__init_timer` installs the callback into
`struct timer_list.function` (BTF offset 24) at `kernel/time/timer.c:857`
(`timer->function = func`; also `:854` `entry.pprev = NULL`). Arming is
`__mod_timer` (reached through `add_timer`, `add_timer_local`,
`add_timer_global` — `kernel/time/timer.c:1247,1265,1283` — and `mod_timer`,
all outside the closure and inlined/not directly called from cohort roots),
which links `struct timer_list.entry` (hlist_node, offset 0) into the per-CPU
base and sets `expires` (offset 16) and `flags` (offset 32).

Inverse: `__timer_delete(timer, shutdown)` at `kernel/time/timer.c:1362`
deactivates via `detach_if_pending` and, when `shutdown`, clears
`timer->function = NULL` (`:1383`); `__try_to_del_timer_sync` does the same at
`:1464`. `timer_delete` / `timer_delete_sync` / `del_timer_sync` are the public
wrappers; they are defined in the module IR but outside the closure.

| register | cohort roots / sites | closure roots / sites | inverse | inverse cohort roots / sites | inverse closure roots / sites | storage (BTF offset) | inverse in closure | pairable from cohort |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `__mod_timer` (via `add_timer`, `add_timer_local`, `add_timer_global`, `mod_timer`) | 2 / 2 | 7 / 7 | `__timer_delete` | 0 / 0 | 2 / 2 | `timer_list.entry` hlist_node (0), `.expires` (16), `.flags` (32) | in closure | no |
| `add_timer_on` | 1 / 1 | 4 / 5 | `__timer_delete` | 0 / 0 | 2 / 2 | `timer_list.entry` hlist_node (0), `.expires` (16) | in closure | no |
| `enqueue_timer` (inner step of `internal_add_timer`, `kernel/time/timer.c:645`) | 1 / 1 | 2 / 2 | `__timer_delete` / `detach_if_pending` | 0 / 0, 1 / 1 | 2 / 2, 3 / 3 | `timer_list.entry` hlist_node (0) | in closure | no (different caller) |

Cohort register callers: `note_interrupt` (`kernel/irq/spurious.c:377`,
`mod_timer`) and `schedule_timeout` (`kernel/time/sleep_timeout.c:98`,
`add_timer`) for `__mod_timer`; `add_interrupt_randomness`
(`drivers/char/random.c:1120`, `add_timer_on`); `internal_add_timer` for
`enqueue_timer`. `schedule_timeout` is the only cohort root that pairs arming
with a retirement: it calls `timer_delete_sync` on the same stack timer at
`kernel/time/sleep_timeout.c:100`, but that inverse is outside the closure and
is reached only through `__mod_timer`'s callee `__try_to_del_timer_sync`, which
*is* in the closure (2 / 2 cohort roots, 3 / 4 closure). So the ledger record
must bind the timer to its owning object (`fast_pool->mix`, `timer.timer` on
`schedule_timeout`'s stack) — the inverse has no pointer of its own.

## 2. High-resolution timers (`hrtimer`)

Register path: `__hrtimer_setup` (`kernel/time/hrtimer.c:1780`) sets
`struct hrtimer.base` (offset 48) at `:1797`, links `struct hrtimer.node`
(timerqueue_linked_node, offset 0) via `timerqueue_linked_init` at `:1798`
(`include/linux/timerqueue.h:69`), and stores the callback with
`ACCESS_PRIVATE(timer, function) = fn / hrtimer_dummy_timeout` at `:1800-1803`
(`struct hrtimer.function`, offset 72). `hrtimer_setup` is the public wrapper
(cohort 1 / 2, closure 1 / 2). Arming is `hrtimer_start_range_ns` (offset 0/48
via `enqueue_hrtimer`).

Inverse: `hrtimer_try_to_cancel` (`kernel/time/hrtimer.c:1509`) removes the
timer via `__remove_hrtimer`; `hrtimer_cancel` is its public wrapper and is
outside the closure (0 / 0 both scopes).

| register | cohort roots / sites | closure roots / sites | inverse | inverse cohort roots / sites | inverse closure roots / sites | storage (BTF offset) | inverse in closure | pairable from cohort |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `__hrtimer_setup` (via `hrtimer_setup`) | 1 / 1 | 1 / 1 | `hrtimer_try_to_cancel` | 2 / 2 | 7 / 7 | `hrtimer.node` (0), `.base` (48), `.function` (72) | in closure | no |
| `hrtimer_start_range_ns` | 2 / 2 | 6 / 6 | `hrtimer_try_to_cancel` | 2 / 2 | 7 / 7 | `hrtimer.node` (0), `.base` (48) | in closure | **yes** — `serial8250_start_tx` |
| `enqueue_hrtimer` (inner step) | 2 / 2 | 2 / 2 | `__remove_hrtimer` | 2 / 2 | 3 / 3 | `hrtimer.node` (0), `.base` (48) | in closure | **yes** — `__hrtimer_run_queues` (expiry path) |

`serial8250_start_tx` (`drivers/tty/serial/8250/8250_port.c`) is the one cohort
root that both starts and cancels a hrtimer: it cancels the transmit-stop timer
at `:1483` and starts it later; the object is `em485->stop_tx_timer`. This is the
only timer-family pair in the BusyBox closure where register and inverse are in
the same cohort caller, i.e. the only one whose revert is demonstrably reachable
without identity escape.

## 3. Work items (`work_struct`, `delayed_work`)

Register path: `__INIT_WORK` *(inlined)* stores the callback into
`struct work_struct.func` (BTF offset 24) at `include/linux/workqueue.h:284-310`
(`_work->func = _func`); it is inlined into its callers, so it has no direct call
sites in either scope. `INIT_DELAYED_WORK` similarly initialises
`struct delayed_work.work` (offset 0) plus its embedded
`struct timer_list.timer` (offset 32). Queueing is `queue_work_on` (links
`struct work_struct.entry`, list_head, offset 8; `work_struct.data` at offset 0
carries the pool id) and `queue_delayed_work_on` (also arms
`delayed_work.timer`, 32). `__queue_work` / `__queue_delayed_work` are the inner
steps; `cpu_stop_queue_work` queues on the local stopper's per-CPU work list.

Inverse: `__flush_work` (`kernel/workqueue.c`) waits for and returns the work to
idle; `cancel_work_sync` / `flush_work` / `flush_workqueue` are the public
wrappers and are outside the closure (0 / 0 both scopes).

| register | cohort roots / sites | closure roots / sites | inverse | inverse cohort roots / sites | inverse closure roots / sites | storage (BTF offset) | inverse in closure | pairable from cohort |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `__INIT_WORK` *(inlined)* | 0 / 0 | 0 / 0 | `__flush_work` | 0 / 0 | 3 / 3 | `work_struct.func` (24) | in closure | no |
| `queue_work_on` (via inlined `queue_work`, `schedule_work`) | 9 / 10 | 26 / 27 | `__flush_work` | 0 / 0 | 3 / 3 | `work_struct.entry` list_head (8); `work_struct.data` (0) | in closure | no |
| `queue_delayed_work_on` | 1 / 1 | 5 / 5 | `__flush_work` | 0 / 0 | 3 / 3 | `delayed_work.work` (0) + `delayed_work.timer` (32) | in closure | no |
| `__queue_work` (inner step) | 0 / 0 | 2 / 2 | `__flush_work` | 0 / 0 | 3 / 3 | `work_struct.entry` list_head (8) | in closure | no |
| `__queue_delayed_work` (inner step) | 0 / 0 | 2 / 2 | `__flush_work` | 0 / 0 | 3 / 3 | `delayed_work.work` (0) + `delayed_work.timer` (32) | in closure | no |
| `cpu_stop_queue_work` | 1 / 1 | 2 / 2 | `__flush_work` | 0 / 0 | 3 / 3 | `cpu_stopper.works` (per-CPU struct member) | in closure | no |

Cohort `queue_work_on` callers: `arch_scale_freq_tick`, `rcu_gp_cleanup`,
`update_wall_time`, `pcpu_alloc_noprof` (×2), `free_percpu`,
`__vmalloc_node_range_noprof`, `pidfs_remove_pid`, `pidfs_free_pid`,
`tty_kref_put`. No cohort root both queues and flushes a work item; the three
closure `__flush_work` sites are teardown paths in the closure only, so every
work-item registration in the BusyBox closure currently escapes its inverse.

## 4. Wait queues (`wait_queue_head` / `wait_queue_entry`)

Register path: `add_wait_queue` (`kernel/sched/wait.c`) or
`prepare_to_wait_event` (`kernel/sched/wait.c`) links the entry into
`struct wait_queue_head.head` (list_head) through
`struct wait_queue_entry.entry` (list_head, BTF offset 24). The callback
(`wait_queue_entry.func`, offset 16) is set once at init by
`init_wait_entry` (`kernel/sched/wait.c:284`) or
`init_waitqueue_func_entry`.

Inverse: `finish_wait` (`kernel/sched/wait.c:375`) unlinks via
`list_del_init(&wq_entry->entry)` and restores `TASK_RUNNING`. The older public
inverse `remove_wait_queue` (`kernel/sched/wait.c`) is used by callers that add
with `add_wait_queue` directly; it is **outside the closure** (0 / 0 both
scopes) even though its symbol exists in the module IR. This is the clearest
instance of the escaped-registration problem: the entry usually lives on the
waiter's stack, so the owner of the `wait_queue_head` cannot retire it; only the
waiter knows the entry address.

| register | cohort roots / sites | closure roots / sites | inverse | inverse cohort roots / sites | inverse closure roots / sites | storage (BTF offset) | inverse in closure | pairable from cohort |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `add_wait_queue` | 3 / 3 | 3 / 3 | `finish_wait` (`remove_wait_queue`) | 8 / 9 (0 / 0) | 22 / 27 (0 / 0) | `wait_queue_head.head` list_head + `wait_queue_entry.entry` (24) | in closure (`remove_wait_queue` outside) | no (`do_wait`, `n_tty_write`, `d_wait_lookup` add only) |
| `prepare_to_wait_event` | 8 / 9 | 19 / 22 | `finish_wait` | 8 / 9 | 22 / 27 | `wait_queue_entry.entry` list_head (24) | in closure | **yes, in all 8 cohort roots** |
| `__wake_up_common` (walk of `wait_queue_head.head`) | 1 / 1 | 3 / 3 | — | — | — | `wait_queue_head.head` | — | wakes entries owned by others |

Cohort roots pairing `prepare_to_wait_event` with `finish_wait` on the same
`wait_queue_entry`: `__ps2_command` (`drivers/input/serio/libps2.c`, two
entries), `ps2_do_sendbyte`, `anon_pipe_read` / `anon_pipe_write`
(`fs/pipe.c`, `finish_wait` at `:1108`), `evict` (`fs/inode.c`, `:561,642,2561`),
`expand_files` (`fs/file.c`), `inode_wait_for_writeback`
(`fs/fs-writeback.c:1629,1637`), `perf_event_exit_task_context`
(`kernel/events/core.c`). These are the restart/continuation sites
component-switching.md:175-179 names for pipe waits. The three
`add_wait_queue`-only roots add entries whose inverse is either in a different
function or outside the closure: `do_wait` (`kernel/exit.c:1724`,
`wo->child_wait`) is retired by `__do_wait`; `n_tty_write`
(`drivers/tty/n_tty.c:2354`, stack `wait`) retires it only via its own later
`remove_wait_queue`/`finish_wait` path (absent from the cohort call set);
`d_wait_lookup` (`fs/dcache.c:2654`, static) registers a stack entry on
`dentry->d_wait`, which is woken from the `d_add`/`__d_add` path — the
registration is short-lived, but `struct dentry.d_wait` must stay alive until
`finish_wait`.

## 5. File descriptors, task work and wake lists

None of these are `const ops` tables; they are pointer/handle stores into
per-process or per-task storage whose inverse is a lifetime release.

Register/inverse:

* `fd_install` (`fs/file.c`) stores `file` into
  `files_struct.fdt` -> `struct fdtable.fd[fd]` (`fdtable.fd`, BTF offset 8).
  Inverse is `fput` (drop the install reference) whose final `__fput`
  (`fs/file_table.c:515`) runs `fops_put`, `dput`, `mntput`. `fd_install` is
  documented (`fs/file.c`) as consuming one reference, so install and `fput`
  are the ledger pair; `alloc_fd` is the separate slot reservation whose
  inverse is `put_unused_fd` -> `__put_unused_fd` (`fs/file.c:628`), clearing
  `fdtable.open_fds` (offset 24) and `files_struct.next_fd`.
* `task_work_add` (`kernel/task_work.c:59`) pushes `work` onto
  `task_struct.task_works` via `callback_head.next` (offset 0). Its inverse for
  a not-yet-run item is `task_work_cancel_match`.
* `fasync_insert_entry` (`fs/fcntl.c:1049`) links a new `struct fasync_struct`
  onto the `struct fasync_struct *` head (`fapp`, stored at `file.f_owner` /
  inode `i_fasync`) through `fasync_struct.fa_next` (offset 16) with
  `rcu_assign_pointer`. Inverse is `fasync_remove_entry` (`fs/fcntl.c:1001`).
* `wake_q_add` (`kernel/sched/core.c:1112`) chains `task_struct.wake_q`
  (`wake_q_node.next`, offset 0) onto a **caller-local** `wake_q_head`;
  `wake_up_q` is the inverse. The head is not a global, so the ledger record
  must name the caller frame, not an object field.

| register | cohort roots / sites | closure roots / sites | inverse | inverse cohort roots / sites | inverse closure roots / sites | storage (BTF offset) | inverse in closure | pairable from cohort |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `fd_install` | 5 / 7 | 5 / 7 | `fput` (final `__fput`) | 24 / 32 (2 / 2) | 37 / 47 (2 / 2) | `files_struct.fdt` -> `fdtable.fd[]` (8); `.open_fds` (24) | in closure | **yes** — `copy_process` (`kernel/fork.c:2519` install, `:2546` fput), `do_pipe2` (`fs/pipe.c:1047` install, `:1041` fput) |
| `alloc_fd` | 4 / 5 | 5 / 6 | `put_unused_fd` -> `__put_unused_fd` | 4 / 5 (2 / 2) | 6 / 7 (3 / 3) | `fdtable.open_fds` (24), `files_struct.next_fd` | in closure | **yes** — `__do_pipe_flags` (`fs/pipe.c:1010`), `do_sys_openat2` (`fs/open.c`) |
| `task_work_add` | 2 / 2 | 6 / 6 | `task_work_cancel_match` | 1 / 1 | 1 / 1 | `task_struct.task_works` -> `callback_head.next` (0) | in closure | no (`uprobe_copy_process`, `__fput_deferred` add; cancel is `unwind_deferred_task_exit`) |
| `fasync_insert_entry` | 0 / 0 | 1 / 1 | `fasync_remove_entry` | 0 / 0 | 2 / 2 | `fasync_struct *` head -> `fasync_struct.fa_next` (16) | in closure | no cohort roots; closed by the in-closure `fasync_helper`/`fasync_free` path |
| `wake_q_add` | 0 / 0 | 4 / 4 | `wake_up_q` | 1 / 1 | 9 / 14 | `task_struct.wake_q` -> `wake_q_node.next` (0); head is caller-local | in closure | no cohort roots; the one inverse root is `downgrade_write` (`kernel/locking/rwsem.c:615,1050`) |

`fd_install`/`fput` and `alloc_fd`/`put_unused_fd` are the two fd-family pairs
demonstrably closed inside single cohort callers. `do_open_execat` /
`begin_new_exec` / `bprm_execve` install fds in one place and release them in
`free_bprm` (`fs/exec.c:1387`), which is a different cohort caller; the ledger
must therefore bind the descriptor and the `struct file` together rather than
relying on caller identity.

## 6. Ops tables (`const struct *_operations`)

The registered object is a `const struct *_operations` in `.rodata`. There is no
register/unregister function for most of these: the **registration is the store**
of the table address into a persistent object's ops pointer, and the **inverse is
the store of the replaced pointer plus the release of the old one** (usually
`fops_put`, or the destruction of the object that owns the pointer). A table
whose pointer is never restored before the owning object dies is reverted by
object lifetime, not by a store.

| register (store) | cohort roots / sites | closure roots / sites | inverse | storage (BTF offset) | inverse in closure | revert |
| --- | --- | --- | --- | --- | --- | --- |
| `do_dentry_open` (`fs/open.c:901` `&empty_fops`, `:918` `fops_get(inode->i_fop)`) | 1 / 2 | 1 / 2 | `fops_put` / `__fput` | `struct file.f_op` (8) | in closure | restore or file release |
| `chrdev_open` (`fs/char_dev.c:409`, `replace_fops`) | 1 / 1 | 1 / 1 | `fops_put` inside `replace_fops` (`include/linux/fs.h:2358-2363`) then `__fput` | `struct file.f_op` (8) | in closure | the replaced pointer is dropped at the same site |
| `memory_open` (`drivers/char/mem.c:736`) | 1 / 1 | 1 / 1 | `__fput` | `struct file.f_op` (8) | in closure | file release |
| `file_init_path` / `init_file` (`fs/file_table.c:379` / `:211`) | 2 / 2 | 2 / 2 | `__fput` | `struct file.f_op` (8) | in closure | file release |
| `__tty_hangup` (`drivers/tty/tty_io.c:612`, `&hung_up_tty_fops`) | 1 / 1 | 1 / 1 | none in closure | `struct file.f_op` (8) | — | **not reverted**; the file keeps `hung_up_tty_fops` until release |
| `inode_init_always_gfp` (`fs/inode.c:239-240`) | 1 / 2 | 1 / 2 | `destroy_inode` -> `free_inode_nonrcu` | `struct inode.i_op` (16), `.i_fop` (304) | in closure | object lifetime |
| `shmem_get_inode` (`mm/shmem.c:3110-3125`), `shmem_symlink` (`:4113-4121`) | 2 / 8 | 2 / 8 | `destroy_inode` | `i_op` (16), `i_fop` (304) | in closure | object lifetime |
| `proc_pid_instantiate` / `proc_pident_instantiate` / `proc_pid_make_inode` (`fs/proc/base.c:3472-3473`, `:2683-2685`, `:1948`) | 3 / 4 | 3 / 4 | `destroy_inode` | `i_op` (16), `i_fop` (304) | in closure | object lifetime |
| `create_pipe_files` (`fs/pipe.c:903`) | 1 / 1 | 1 / 1 | `free_inode_nonrcu` | `inode.i_fop` (304) | in closure | object lifetime |
| `ramfs_get_inode` / `kernfs_get_inode` / `simple_fill_super` / 32 further closure stores | 0 / 0 | 35 / 35 (`i_op`), 32 / 32 (`i_fop`) | `destroy_inode` | `i_op` (16), `i_fop` (304) | in closure | object lifetime |
| `alloc_super` (`fs/super.c:375`) + 10 `*_fill_super` | 0 / 0 | 11 / 11 | `deactivate_locked_super` | `struct super_block.s_op` (48) | in closure | object lifetime |
| `shmem_get_inode` / `shmem_symlink` (`mm/shmem.c:3114`, `:4117`) | 2 / 2 | 2 / 2 | inode release | `struct address_space.a_ops` (96) | in closure | object lifetime |
| `alloc_tty_struct` (`drivers/tty/tty_io.c:3129`) | 0 / 0 | 1 / 1 | `release_tty` | `struct tty_struct.ops` (32) | in closure | object lifetime |
| `__d_alloc` (`include/linux/lockref.h:45`, misattributed in the census) | 1 / 1 | 1 / 1 | dentry flags | `struct dentry.d_op` (96) | — | `d_set_d_op` sets flags; clear path only in `__dentry_kill` |

Totals by pointer: `file.f_op` 6 cohort / 7 closure stores; `inode.i_op` 9 / 44;
`inode.i_fop` 9 / 41; `super_block.s_op` 0 / 11; `address_space.a_ops` 2 / 5;
`tty_struct.ops` 0 / 1. In the cohort roots the five `f_op` installs
(`do_dentry_open`, `chrdev_open`, `memory_open`, `file_init_path`,
`init_file`) are all reverted by `__fput`/`__fops_put` on the same `struct file`
when it is released, so the ledger record can be keyed on the file. The
`inode.i_op`/`i_fop` installs have no store-level inverse at all: the pointer
stays until `destroy_inode`; the record is an object-lifetime effect.
`__tty_hangup`'s store is the one ops-table registration in the cohort with no
inverse anywhere in the closure.

## 7. Index trees and maps

Linked structures whose node is embedded in the object: the registration is the
insert, the inverse is the erase that removes the node (and often clears the node
so a second erase is detectable). Columns follow section 1.

| register | cohort roots / sites | closure roots / sites | inverse | inverse cohort roots / sites | inverse closure roots / sites | storage (BTF offset) | inverse in closure | pairable from cohort |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `rb_insert_color` (with `rb_link_node`) | 2 / 2 | 9 / 10 | `rb_erase` | 1 / 1 | 14 / 20 | `rb_node` inside the enclosing object (`vmap_area.rb_node`; `mount.mnt_node`) | in closure | **yes, for vmap areas only** |
| `__d_add` | 2 / 2 | 2 / 2 | `__d_lookup_unhash` | 1 / 1 | 4 / 4 | `dentry.d_hash` hlist; `dentry.d_u.d_alias` hlist | in closure | **yes** — `d_add` (`fs/dcache.c:2824`) |
| `d_add` (via `simple_lookup`) | 1 / 1 | 1 / 1 | `__d_lookup_unhash` (via the in-closure `d_add`) | 1 / 1 | 4 / 4 | `dentry.d_hash` hlist | in closure | yes, through `d_add` |
| `d_lru_add` | 1 / 1 | 2 / 2 | `d_lru_del` | 2 / 2 | 2 / 2 | `dentry.d_lru` list_head, on `super_block.s_dentry_lru` | in closure | no (`finish_dput` adds; `__dentry_kill`/`to_shrink_list` delete) |
| `list_lru_add` | 1 / 1 | 2 / 2 | `list_lru_del` | 2 / 2 | 2 / 2 | `list_lru_one.list` (16) under `list_lru_node` | in closure | no (same as `d_lru_*`) |
| `mas_store_gfp` | 5 / 5 | 5 / 5 | `mas_destroy` | 4 / 5 | 10 / 11 | maple nodes under `maple_tree.ma_root` (8); the VMA tree `mm->mm_mt` | in closure | **yes** — `dup_mmap`, `mmap_region` |
| `mtree_alloc_cyclic` (via `simple_offset_add`) | 1 / 1 | 1 / 1 | `mtree_erase` (via `simple_offset_remove`) | 1 / 1 | 1 / 1 | maple tree inside `offset_ctx.mt` (directory offsets) | in closure | no — register in `simple_offset_add` (`fs/libfs.c:297`), erase in `shmem_symlink` error path (`mm/shmem.c:4135`) |
| `timerqueue_linked_add` | 1 / 1 | 2 / 2 | `timerqueue_linked_del` | 0 / 0 | 0 / 0 | `hrtimer.node` (0) = `timerqueue_linked_node.node` | **inlined, no call site** | no inverse call site exists |
| `percpu_counter_add_batch` | 17 / 22 | 26 / 32 | `percpu_counter_destroy_many` | 1 / 1 | 1 / 1 | `percpu_counter.count` (8), `.counters` (32), `.list` (16) | in closure | no — destruction only in `__mmdrop` |
| `rhashtable_insert_slow` (via `pidfs_add_pid`) | 1 / 1 | 1 / 1 | `rhashtable_free_and_destroy` | 0 / 0 | 1 / 1 | `bucket_table.buckets`; head at `pidfs.pidfs_ht` | in closure | no (`simple_xattr_cache_cleanup` only) |
| `idr_alloc` (via `alloc_pid`) | 1 / 1 | 1 / 1 | `idr_destroy` | 0 / 0 | 1 / 1 | `xarray.xa_head` (8) inside `idr` (`pid_namespace.idr`) | in closure | no (`kernfs_put`) |
| `idr_alloc_cyclic` (via `alloc_pid`) | 1 / 1 | 2 / 2 | `idr_destroy` | 0 / 0 | 1 / 1 | `xarray.xa_head` (8) inside `idr` | in closure | no |
| `ida_alloc_range` | 0 / 0 | 3 / 3 | `ida_free` | 0 / 0 | 5 / 5 | `xarray.xa_head` (8) inside `ida` | in closure | no cohort roots |
| `sysfs_create_file_ns` (via `ps2pp_detect`) | 1 / 1 | 1 / 1 | `sysfs_remove_group` -> `kernfs_remove` | 0 / 0 | 3 / 3 | kernfs attribute `kernfs_node` under the kobject's `sd` | in closure | no |
| `__kernfs_create_file` / `kernfs_add_one` | 0 / 0 | 2 / 2 | `kernfs_remove` | 0 / 0 | 3 / 3 | `kernfs_node.rb` (24) in `dir.children` | in closure | no |

The only tree families in the BusyBox cohort with a same-caller inverse are the
vmap-area rbtree (`insert_vmap_area` `mm/vmalloc.c:1273` inserts; the free path
`:1303-1307` erases) and the maple VMA tree (`mas_store_gfp`/`mas_destroy` in
`dup_mmap` and `mmap_region`). `mnt_add_to_ns` inserts a mount into the namespace
rbtree (`fs/namespace.c:1099`); the erase is `mnt_erase` (`fs/mount.h:216`) from
`umount_one`/`umount_tree`, in the closure but not the cohort, while the cohort
root calling `rb_erase` is `attach_recursive_mnt` (its lock-downgrade path).
Directory-offset maple trees, dcache LRU, percpu counters, rhashtables and IDRs
all register in one cohort root and destroy only during teardown.

`timerqueue_linked_del` is a unique case: it exists in
`include/linux/timerqueue.h` as a `static inline` and is used by the closure's
`__remove_hrtimer`, yet the census shows **zero call sites in both scopes**
because the compiler inlined it into `__remove_hrtimer` and attributed the walk
there. BTF and source show the pair; the census cannot. This pair is reported by
source, not by count.

## 8. Inlined callback stores and irq_work

Several registration idioms have no call site in either scope because the
register half is a `static inline` or macro that the compiler folded into the
caller: `timer_init_key`/`timer_setup` (`include/linux/timer.h`),
`__INIT_WORK` (`include/linux/workqueue.h:284-310`), `init_irq_work`
(`include/linux/irq_work.h:32-35`), `init_wait_entry`/`init_task_work`. Their
inverse (`__timer_delete` clearing `function`, `__flush_work`, `irq_work_sync`,
`finish_wait`) *does* appear as a call site, so the pair must be recognised by
the field store in the caller body, not by a register call site. The census
exposes exactly those stores in `field:` attribution (`struct.timer_list`,
`struct.work_struct`, `struct.irq_work`, `struct.wait_queue_entry`,
`struct.ftrace_ops`).

| register (inlined) | closure roots / sites | inverse | inverse cohort roots / sites | inverse closure roots / sites | storage (BTF offset) |
| --- | --- | --- | --- | --- | --- |
| `timer_setup` / `timer_setup_on_stack` -> `__init_timer` | 0 / 0 (inlined; field store in caller) | `__timer_delete` | 0 / 0 | 2 / 2 | `timer_list.function` (24) |
| `__INIT_WORK` / `INIT_DELAYED_WORK` | 0 / 0 (inlined) | `__flush_work` | 0 / 0 | 3 / 3 | `work_struct.func` (24) |
| `init_irq_work` (`IRQ_WORK_INIT`) | 0 / 0 (inlined) | `irq_work_sync` | 0 / 0 | 2 / 3 | `irq_work.func` (16) |
| `init_wait_entry` / `init_waitqueue_func_entry` | 0 / 0 (inlined) | `finish_wait` | 8 / 9 | 22 / 27 | `wait_queue_entry.func` (16) |
| `init_task_work` | 0 / 0 (inlined) | `task_work_cancel_match` | 1 / 1 | 1 / 1 | `callback_head.func` (8) |
| `fgraph_init_ops` / `ftrace_allocate_ftrace_ops` | 0 / 0 (trace); field store `ftrace_ops.func` (16) | `ftrace_shutdown*` | 0 / 0 | — | `ftrace_ops.func` (16) |

`irq_work` as a queueable object: the *enqueue* half is not inlined and is
visible. `irq_work_queue` has 2 / 2 cohort roots (`pidfs_add_pid`,
`task_work_add` — the `TWA_NMI_CURRENT` path) and 14 / 17 closure roots;
`irq_work_queue_on` has 1 / 1 cohort (`kick_pool`) and 1 / 1 closure. The
inverse `irq_work_sync` has 0 / 0 cohort roots and 2 / 3 closure roots, so every
irq_work queued by a cohort root escapes its drain; like `wake_q`, the drain is
keyed on the `struct irq_work` address, which the cohort root owns.

## 9. Zero-site registration families

Families whose register **and** inverse bodies exist in the module IR but which
no cohort root calls (0 / 0 in every column above and below). These are
registrations the BusyBox configuration performs through driver probe paths
that are never entered, or through inlined wrappers whose stores are already
covered by section 8.

| register family | inverse | storage | status |
| --- | --- | --- | --- |
| `blocking_notifier_chain_register`, `atomic_notifier_chain_register`, `raw_notifier_chain_register`, `srcu_notifier_chain_register`, `bus_register_notifier` | `*_notifier_chain_unregister` | `notifier_block.notifier_call` | in IR, not reached by this closure |
| `request_threaded_irq` | `free_irq` | `irqaction.handler` / `.thread_fn` | in IR, not reached |
| `device_register` / `device_add` | `device_del` | `device_private.knode` / `kobject` | in IR, not reached |
| `class_register`, `bus_register`, `driver_register`, `__platform_driver_register` | their `*_unregister` | `subsys_private.klist_*`, `klist_node` | in IR, not reached |
| `kobject_add` / `kobject_init_and_add` | `kobject_del` | `kobject.name`/`kobj_type` | in IR, not reached |
| `proc_create` / `proc_create_data`, `sysfs_create_group` | `proc_remove`, `sysfs_remove_group` | `proc_dir_entry`, `attribute_group` | in IR, not reached |
| `debugfs_create_file` / `debugfs_create_dir`, `request_irq`, `platform_driver_register` | — | — | **absent from the module IR** |

These are **not reached by this closure**, not absent from the kernel: `in IR`
means a body exists in the linked module IR (`graph.json` has a declaration and
callees) but no cohort or closure root calls it. `absent from the module IR`
means the symbol has no body at all in this build (e.g. `request_irq` is a
macro over `request_threaded_irq`; `debugfs_*` is not compiled in). The two
families with an in-cohort register half but a zero-cohort inverse are
`sysfs_create_file_ns` (1 / 1) vs `sysfs_remove_group` (0 / 0) and
`percpu_counter_add_batch` (17 / 22) vs `percpu_counter_destroy_many` (0 / 0
cohort, teardown-only).

## 10. Deferred callbacks (RCU and cross-CPU)

Register path: `call_rcu(&obj->rcu, fn)` publishes `callback_head.func`
(BTF offset 8; `.next` at 0) into the current CPU's RCU queue and schedules the
callback for after a grace period. `synchronize_rcu*` is the *wait* half, not
the inverse: once queued, a callback cannot be cancelled — the inverse is the
callback running. The ledger record therefore must name the container object and
the `rcu_head` member offset, since the callback mutates the object.

In the BusyBox cohort the callback registrations are the `kfree_rcu` macro
sites (`include/linux/rcupdate.h:1099-1121`, `kvfree_call_rcu`); the census
attributes them to `kvfree_call_rcu` (2 / 2 cohort) plus the inlined
`call_rcu`-with-func form (22 / 23 cohort).

| register | cohort roots / sites | closure roots / sites | release / inverse | storage (BTF offset) | notes |
| --- | --- | --- | --- | --- | --- |
| `call_rcu` (explicit callback) | 22 / 23 | 58 / 69 | callback itself (`func`) | `callback_head.func` (8) in the container object | cohort callers include `dentry_free`, `destroy_inode`, `put_task_struct_rcu_user`, `free_pid`, `__put_cred`, `free_slab`, `tlb_remove_table` |
| `kvfree_call_rcu` (via `kfree_rcu`) | 2 / 2 | 13 / 15 | the queued free | `callback_head` member of the freed object | cohort roots: `put_ucounts` (`kernel/ucount.c:198`, `struct ucounts.rcu` at 32), `ri_free` (`kernel/events/uprobes.c:1966`, `struct return_instance.rcu` at 56) |
| `synchronize_rcu` (wait, not inverse) | 2 / 2 | 6 / 6 | — | — | `expand_files`, `kvfree_call_rcu` |
| `synchronize_rcu_expedited` (wait) | 1 / 1 | 2 / 2 | — | — | `namespace_unlock` |
| `synchronize_srcu` (wait) | 0 / 0 | 1 / 1 | — | — | closure-only |
| `smp_call_function_single` | 0 / 0 | 5 / 5 | the remote function returning | caller-supplied `csd` | closure-only; the cohort queues cross-CPU work through `irq_work_queue` instead (section 8) |

`call_rcu_tasks` / `call_rcu_tasks_trace`, `queue_rcu_work`, `rcu_barrier`,
`srcu_barrier`, `smp_call_function_many` and `on_each_cpu` are in the module IR
but have 0 / 0 in both scopes. `init_rcu_head` is a `static inline` with no call
site. Because every cohort `call_rcu` registration is released only by the timer
of a grace period — never by the registering root — a component switch cannot
wait for or cancel these effects; it must keep the object alive until the
callback has run (the "escaped registration" case of component-switching.md
24-26 in its purest form).

## 11. Inode LRU and reverse-mapping interval trees

Three more embedded-`rb_node`/`list_head` families whose register and inverse
both occur in cohort bodies. Columns follow section 1; storage names the member
holding the node, not the tree root.

| register | cohort roots / sites | closure roots / sites | inverse | inverse cohort roots / sites | inverse closure roots / sites | storage (BTF offset) | inverse in closure | pairable from cohort |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `list_lru_add_obj` (via `__inode_lru_list_add`; inlined to 0 sites) | 0 / 0 | 0 / 0 | `list_lru_del_obj` (via `inode_lru_list_del`) | 0 / 0 | 0 / 0 | `inode.i_lru` list_head (208) on `super_block.s_inode_lru` (1072) | in closure | yes by source — `__inode_lru_list_add` (`fs/inode.c:567`) at `:585` vs `inode_lru_list_del` (`:594`) at `:598`, both reached from `iput`; neither helper has a census call site |
| `vma_interval_tree_insert` (from `__vma_link_file`, `vma_complete`) | 2 / 3 | 2 / 3 | `vma_interval_tree_remove` (from `__remove_shared_vm_struct`, `vma_prepare`) | 2 / 3 | 2 / 3 | `vm_area_struct.shared.rb` rb_node (136; `mm/interval_tree.c:18`) under `address_space.i_mmap` (64) | in closure | **yes** — `vma_prepare` removes (`mm/vma.c:327`) and `vma_complete` re-inserts (`mm/vma.c:342`) the same VMA around every modification |
| `anon_vma_interval_tree_insert` (from `__anon_vma_prepare`, `anon_vma_clone`, `anon_vma_fork`, `expand_downwards`, `vma_complete`) | 5 / 6 | 5 / 6 | `anon_vma_interval_tree_remove` (from `expand_downwards`, `unlink_anon_vmas`, `vma_prepare`) | 3 / 4 | 3 / 4 | `anon_vma_chain.rb` rb_node (32) under `anon_vma.rb_root` | in closure | **yes** — `vma_prepare`/`vma_complete` call `anon_vma_interval_tree_pre_update_vma`/`post_update_vma` (`mm/vma.c:315/364`) on the same `anon_vma_chain` list; `expand_downwards` also removes at `:3258` and re-inserts at `:3263` |
| `__remove_shared_vm_struct` | 2 / 3 | 2 / 3 | the re-insert in `vma_complete` | 2 / 3 (insert sites above) | 2 / 3 | `vm_area_struct.vm_file` (88) -> `address_space.i_mmap` | in closure | same caller via `vma_prepare`/`vma_complete` |
| `unlink_file_vma_batch_add` (fill batch) | 1 / 2 | 1 / 2 | `unlink_file_vma_batch_final` -> `unlink_file_vma_batch_process` | 0 / 0 -> 2 / 2 | 0 / 0 -> 2 / 2 | `unlink_vma_file_batch.vmas[8]` (`mm/vma.h:26`), caller-local | in closure | **yes, same caller** — `free_pgtables` (`mm/memory.c:404,415` add; `:417` final) |

The inode-LRU pair is invisible to the census twice over: `__inode_lru_list_add`
is a non-inline `static` reached only from `inode_lru_list_add` (`fs/inode.c:589`),
yet `iput` still shows `__inode_lru_list_add` 1 / 1 cohort (6 / 6 closure) and the
erase 0 / 0 because `inode_lru_list_del` is inlined into `evict` (`fs/inode.c:919`,
`:1957`). So the ledger must key this effect on `inode.i_lru` + `i_sb`, not on a
call site. All four families are *within-call* effects: a component switch can
omit them only if it can prove the owning VMA/inode is not observed between the
erase and the re-insert.

## 12. Registration without an inverse call site

Five families whose register half is visible to the census but whose inverse is
either inlined into the teardown path or only reachable from a root outside the
cohort. They are the cases where the ledger cannot be keyed on an inverse call
site at all and must name the object field.

| register | cohort roots / sites | closure roots / sites | inverse | inverse cohort roots / sites | inverse closure roots / sites | storage (BTF offset) | inverse in closure | pairable from cohort |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `exclusive_event_init` (reserves a pmu slot) | 0 / 0 | 1 / 1 (`perf_event_alloc`) | `exclusive_event_destroy` | 0 / 0 | 0 / 0 — **inlined** into `__free_event` (`kernel/events/core.c:5756`) and `__pmu_detach_event` (`:12933`) | `perf_event.attach_state` (172, bits `PERF_ATTACH_TASK` 0x4 / `PERF_ATTACH_EXCLUSIVE` 0x80) guarding `pmu.exclusive_cnt` (112) | in closure (body exists, no call site) | no — `perf_event_release_kernel` (2 / 2 cohort: `do_exit`, `flush_thread`) is the release path, but it calls no destroy symbol |
| `bpf_ksym_add` (via `bpf_prog_kallsyms_add`) | 0 / 0 | 0 / 0 | `bpf_ksym_del` | 0 / 0 | 1 / 2 | `bpf_prog_aux.ksym` (368), `bpf_ksym.lnode` (528) / `.tnode` (544) | in closure | no cohort roots either way; the only closure register root is `__bpf_prog_put_noref` via `bpf_prog_kallsyms_del_all` (`kernel/bpf/core.c:544/547`) |
| `ns_tree_node_add` (via `__ns_tree_add_raw`) | 0 / 0 | 1 / 3 (`copy_mnt_ns`) | `__ns_tree_remove` | 0 / 0 | 1 / 1 (`free_mnt_ns`) | `ns_common.ns_tree_node` / `.ns_unified_node` / `.ns_owner_node` (`include/linux/nstree.h`; `ns_common` union at 96) | in closure | no cohort roots; register and erase are a copy/teardown pair, not a same-caller pair |
| `plist_add` | 0 / 0 | 1 / 1 (`__futex_pivot_hash`) | `plist_del` | 0 / 0 | 1 / 1 (`__futex_pivot_hash`, `kernel/futex/core.c:215/227`) | `futex_q.list` plist_node (0) on `futex_hash_bucket.chain` (8) | in closure | **yes within `__futex_pivot_hash`** (closure only), which rehashes every waiter: delete from the old bucket, insert into the new |
| `delayed_uprobe_add` | 0 / 0 | 0 / 0 — **inlined** into `update_ref_ctr` (`kernel/events/uprobes.c:375`) | `delayed_uprobe_remove` -> `delayed_uprobe_delete` | 1 / 1 (`uprobe_clear_state`) | 2 / 2 (`update_ref_ctr`, `uprobe_clear_state`) | global `delayed_uprobe_list` (`kernel/events/uprobes.c:98`), node `delayed_uprobe.list` (0) | in closure | no — `uprobe_mmap` (2 / 4 cohort: `__mmap_complete`, `vma_complete`) only maps; the remove calls are the in-closure `update_ref_ctr` and the cohort `uprobe_clear_state` |

`exclusive_event_destroy` is the sharpest case: it has a real body in the closure
and is called twice, but because it is `static` and inlined there is no call
symbol, so a ledger keyed on callees sees `exclusive_event_init` 1 / 1 closure
with *no* inverse and the accounting pair `pmu.exclusive_cnt` / `attach_state`
looks one-sided. The same shape recurs throughout the cohort: the register half
of an inline-heavy pair can outlive its inverse in the symbol table even when the
source pairs them exactly one-to-one (`kernel/events/core.c:13487` init,
`:5756`/`:12933` destroy).

## 13. Per-CPU list and batch queues (writeback IO lists, TLB table batches)

Two queue families where the registration is a local insert into a per-CPU or
per-object list and the inverse is a detach that happens in a different function
than the insert. Neither is a pointer store into a resettable ops field: the
effect is list membership, so the ledger record must name the list head and the
owning object.

| register | cohort roots / sites | closure roots / sites | inverse | inverse cohort roots / sites | inverse closure roots / sites | storage (BTF offset) | inverse in closure | pairable from cohort |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `inode_io_list_move_locked` (`list_move` onto a `bdi_writeback` IO list) | 1 / 1 (`__mark_inode_dirty`) | 3 / 3 | `inode_io_list_del` -> `list_del_init` + `inode_state_clear(I_SYNC_QUEUED)` | 1 / 1 (`evict`) | 1 / 1 | `inode.i_io_list` (192) on `bdi_writeback.b_dirty` (24) / `.b_io` (40) / `.b_more_io` (56) / `.b_dirty_time` (72) | in closure | no — register in `__mark_inode_dirty`, unlink in `evict`; both cohort but different roots. `wb_wakeup_delayed` (`fs/fs-writeback.c:154`) queues `wb->dwork` (392) on the same bdi |

The second column of this family is the TLB table batch, which showed up as a
`call_rcu` caller in section 10 and is broken out here because the *register*
half is a local array fill, not a callback registration:

| register | cohort roots / sites | closure roots / sites | inverse | inverse cohort roots / sites | inverse closure roots / sites | storage (BTF offset) | inverse in closure | pairable from cohort |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `tlb_remove_table` (batch a page-table page for free) | 2 / 5 (`__zap_vma_range`, `free_pgd_range`) | 2 / 5 | `tlb_table_flush` -> `tlb_remove_table_free` -> `call_rcu(&batch->rcu, tlb_remove_table_rcu)` | 2 / 2 (`tlb_flush_mmu`, `tlb_remove_table`) | 2 / 2 | `mmu_gather.batch` (8) -> `mmu_table_batch.tables[]` (24), `.nr` (16), `.rcu` (0) | in closure | **yes** — the register caller `free_pgd_range`/`__zap_vma_range` reaches `tlb_table_flush` through `tlb_finish_mmu`/`tlb_flush_mmu` (`mm/mmu_gather.c:294-296,377`) |

The TLB batch is the cohort's only *pointer-array* registration: `tlb_remove_table`
stores the raw table pointer into `mmu_table_batch.tables[i]` and `tlb_table_flush`
hands the whole array to RCU (the cross-CPU inverse of section 10). Because the
array is a `void *tables[]` member, BTF shows no fixed size, so the ledger must
record the count (`.nr`, offset 16) alongside the pointer. A component switch
that replays `tlb_remove_table` must reproduce both the array and the RCU
callback identity, not just the page pointer — the freeing is deferred one grace
period past the flush.

## 14. Task-context pointer swaps (signal action, altstack, creds, comm)

These registrations are `task_struct` (or `sighand_struct`) field stores whose
inverse is either a second store in a paired syscall or the refcount drop on
replacement. The stored value is a user-derived pointer or opaque handle, not a
kernel function, so the effect is visible only as a store in the caller body —
there is no register callee to count. Counts are for the *call site of the
operation that performs the store*, and where the store is inlined that callee
shows 0 / 0.

| register | cohort roots / sites | closure roots / sites | inverse | inverse cohort roots / sites | inverse closure roots / sites | storage (BTF offset) | inverse in closure | pairable from cohort |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `*k = *act` in `do_sigaction` (`kernel/signal.c`, `struct k_sigaction` copy incl. `sa_handler`/`sa_restorer`) | 1 / 1 | 1 / 1 | the next `*k = *act` store, or `flush_sigqueue_mask` when the new disposition is ignored | 2 / 6 (`__send_signal_locked`, `do_sigaction`) | 2 / 6 | `sighand_struct.action[64]` (32, 32 bytes each) | in closure | **yes** — `do_sigaction` installs the action and, when the handler becomes `SIG_IGN`, discards pending signals itself; `sighand_struct` teardown is `__cleanup_sighand` (3 / 3 cohort: `copy_process`, `release_task`, `unshare_sighand`) |
| `sas_ss_*` store in `do_sigaltstack` | 1 / 1 | 1 / 1 | `do_sigaltstack` restore from the sigframe in `restore_altstack` | 1 / 1 | 1 / 1 | `task_struct.sas_ss_sp` (1552), `.sas_ss_size` (1560), `.sas_ss_flags` (1568) | in closure | no — install via `__x64_sys_sigaltstack` (`kernel/signal.c:4462`), restore via `__x64_sys_rt_sigreturn` (`arch/x86/kernel/signal_64.c:265`) in a *different* syscall; no cohort root does both |
| `set_current_blocked(&kmask)` after `current->saved_sigmask = current->blocked` (`kernel/signal.c:3294,3314,4845`) | 0 / 0 (call site absent) | 0 / 0 | `restore_saved_sigmask` -> `__set_current_blocked(&current->saved_sigmask)` (`include/linux/sched/signal.h:541`) | 3 / 3 | 3 / 3 | `task_struct.blocked` (1504), `.real_blocked` (1512), `.saved_sigmask` (1520), `.restore_sigmask` bit (1032) | in closure (as `__set_current_blocked`) | no — `set_user_sigmask` (save) has no census call site, `__set_current_blocked` restore is reached from `__x64_sys_rt_sigreturn`, `arch_do_signal_or_restart`, `signal_setup_done`; register and restore never share a cohort root |
| `rcu_assign_pointer(task->cred, new)` in `commit_creds` | 2 / 6 (`begin_new_exec`, `cap_task_prctl`) | 2 / 6 | the old credential's `put_cred_many(old, 2)` -> `__put_cred` -> `call_rcu` | 4 / 4 | 9 / 10 | `task_struct.cred` (1432), `.real_cred` (1424); old `struct cred` freed by `__put_cred` | in closure | **yes within `commit_creds`** — the same call that installs the new cred drops the two references on the old one (`kernel/cred.c:48,69`); `prepare_creds` 3 / 8 cohort |
| `strscpy_pad` in `__set_task_comm` | 2 / 3 (`__x64_sys_prctl`, `begin_new_exec`) | 2 / 3 | none — the old comm is overwritten in place | 0 / 0 | 0 / 0 | `task_struct.comm[16]` (1440) | — | no — `prctl(PR_SET_NAME)` stores a user string with no release, and `begin_new_exec` overwrites it from the exec filename; the previous value is simply lost |

The signal family is the one place where a *handle-bearing* store (the user
`sa_handler`) and a *lifetime-bearing* store (the cred pointer) live in the same
object: reverting a component switch that replayed `do_sigaction` requires
restoring both the `k_sigaction` copy and any signals the install flushed, while
reverting `commit_creds` requires the old `struct cred`, which is exactly the
pointer the same call is about to free.

## Not yet catalogued

All families the census exposes as paired registrations in the BusyBox closure
are covered above (sections 1-14). Not yet written into a table: the
`simple_xattr` cache and `notifier_block` users that appear only as zero-site
rows in section 9, and per-subsystem `*_register`/`*_unregister` pairs whose
bodies are in the module IR but which no cohort root calls.
