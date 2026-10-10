# Callback-field initialization did not initialize wait-entry links

The first native KVM run of [wait-entry-rebind](../../experiments/proto/wait-entry-rebind/README.md)
used `init_waitqueue_func_entry`, then `prepare_to_wait`, on a zero-initialized
global entry. Its list links remained NULL. `prepare_to_wait` did not recognize
that node as an empty list, and the controller's later `list_del_init` faulted
through those NULL links. The run produced an Oops and `PX1_EXIT=137`, with no
experiment result. Raw: `results/px1-wait-rebind-20261010a/console.log.gz`.

## Cause and correction

The configured `kernel/include/linux/wait.h` helper initializes flags, private
data and callback only. `prepare_to_wait` in `kernel/kernel/sched/wait.c`
expects an already initialized list node before its membership test. Unlike
an unconditional `add_wait_queue`, it does not overwrite arbitrary links.
Adding `INIT_LIST_HEAD(&waiter.entry)` before preparing the wait corrected
the setup. All 17 cases passed in `results/px1-wait-rebind-20261010b/`.

The header also offers `init_wait_func`, which initializes the list along
with the callback fields; this experiment used the explicit initialization.
The failure concerns initial construction, complementing the
[detached-node lifecycle lesson](detached-wait-membership.md). It says nothing
about verifier admission or component switching safety.

## Existing rule

[AGENTS.md](../../AGENTS.md) owns faithful execution evidence and observed
failure reporting. No compiler or kernel change was needed; the correction
is confined to this prototype.
