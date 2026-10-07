# Effect-ledger catalog: paired registration operations in the BusyBox closure

Safe component switching requires every registration `M` performs to be compiled
from the kernel's paired register/unregister idiom into a recorded effect owned
by the version that made it, pointing at `M`'s published entries:
[`docs/design.md`](../design.md:141-147) and
[`component-switching.md`](component-switching.md:219-225) ("Include ops-table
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

Closure-admission caveat ([README.md](README.md:5-6,20-22)): BTF proves layout,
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


## Not yet catalogued

Collected but not yet written into tables: inlined callback stores, irq_work, notifiers,
IRQ handlers, sysfs/kernfs/kobject, device/class/bus/driver, procfs/debugfs,
rbtree/maple/xarray/list_lru/dcache, percpu_counter, rhashtable, idr/ida.
Appendix A records the measured pairs and reachability for those families so the
next section can cite them without re-deriving.

### Appendix A — measured pairs pending write-up

Counts are cohort roots / sites → closure roots / sites for register → inverse.
`same caller` means a cohort root calls both operations for the same object.

| register | inverse | cohort | closure | inverse cohort | inverse closure | inverse symbol |
| --- | --- | --- | --- | --- | --- | --- |
| `add_wait_queue` | `finish_wait` | 3 / 3 | 3 / 3 | 8 / 9 | 22 / 27 | in closure |
| `prepare_to_wait_event` | `finish_wait` | 8 / 9 | 19 / 22 | 8 / 9 | 22 / 27 | in closure; same caller in all 8 cohort roots |
| `fd_install` | `fput` / `__fput` | 5 / 7 | 5 / 7 | 24 / 32, 2 / 2 | 37 / 47, 2 / 2 | in closure; same caller `copy_process`, `do_pipe2` |
| `alloc_fd` | `put_unused_fd` | 4 / 5 | 5 / 6 | 4 / 5 | 6 / 7 | in closure; same caller `__do_pipe_flags`, `do_sys_openat2` |
| `fasync_insert_entry` | `fasync_remove_entry` | 0 / 0 | 1 / 1 | 0 / 0 | 2 / 2 | in closure |
| `task_work_add` | `task_work_cancel_match` | 2 / 2 | 6 / 6 | 1 / 1 | 1 / 1 | in closure |
| `wake_q_add` | `wake_up_q` | 0 / 0 | 4 / 4 | 1 / 1 | 9 / 14 | in closure |
| `rb_insert_color` | `rb_erase` | 2 / 2 | 9 / 10 | 1 / 1 | 14 / 20 | in closure |
| `d_add` / `__d_add` | `__d_lookup_unhash` | 1 / 1, 2 / 2 | 1 / 1, 2 / 2 | 1 / 1 | 4 / 4 | in closure; same caller `d_add` |
| `d_lru_add` / `list_lru_add` | `d_lru_del` / `list_lru_del` | 1 / 1 | 2 / 2 | 2 / 2 | 2 / 2 | in closure |
| `mas_store_gfp` | `mas_destroy` | 5 / 5 | 5 / 5 | 4 / 5 | 10 / 11 | in closure; same caller `dup_mmap`, `mmap_region` |
| `mtree_alloc_cyclic` | `mtree_erase` | 1 / 1 | 1 / 1 | 1 / 1 | 1 / 1 | in closure |
| `percpu_counter_add_batch` | `percpu_counter_destroy_many` | 17 / 22 | 26 / 32 | 1 / 1 | 1 / 1 | in closure |
| `rhashtable_insert_slow` | `rhashtable_free_and_destroy` | 1 / 1 | 1 / 1 | 0 / 0 | 1 / 1 | in closure |
| `idr_alloc` / `idr_alloc_cyclic` | `idr_destroy` | 1 / 1, 1 / 1 | 1 / 1, 2 / 2 | 0 / 0 | 1 / 1 | in closure |
| `ida_alloc_range` | `ida_free` | 0 / 0 | 3 / 3 | 0 / 0 | 5 / 5 | in closure |
| `timerqueue_linked_add` | `timerqueue_linked_del` | 1 / 1 | 2 / 2 | 0 / 0 | 0 / 0 | **absent from IR** |
| `sysfs_create_file_ns` | `sysfs_remove_group` | 1 / 1 | 1 / 1 | 0 / 0 | 3 / 3 | in closure |
| `__kernfs_create_file` / `kernfs_add_one` | `kernfs_remove` | 0 / 0 | 2 / 2 | 0 / 0 | 3 / 3 | in closure |
| ops tables (`f_op`, `i_op`, `i_fop`, `s_op`, `a_ops`, `tty_ops`) | object lifetime / `fops_put` | 7 / 7 (`f_op`) | 7 / 7 | — | — | `fops_put` in closure |

Zero-site families in the cohort (present in the module IR but never called by
a cohort root): notifiers (`blocking/atomic/raw_notifier_chain_register`),
IRQ handlers (`request_threaded_irq`, `free_irq`), device/class/bus/driver
(`device_register`, `class_register`, `bus_register`, `driver_register`),
kobject (`kobject_add`/`kobject_del`), procfs (`proc_create`/`proc_remove`).
These are **not reached by this closure**, not absent from the kernel.
