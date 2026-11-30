# Three callback object lifetimes in the retained alloc root

RQ2/RQ4/RQ5, todo 1. Ten original function definitions are printed from
Native 2470's retained `ir/647.bc.zst`, using installed LLVM 18 and libzstd.
The input is 21,507,402 bytes, decoding to 56,882,600 bytes. Dry run and host
extraction return 0, with ten definitions and zero missing functions. The
excerpts are diagnostic function text, not another source tree or a build.
`functions.csv` retains line counts, byte counts and hashes; `extraction.json`
records the input hash. CC/LD/AR counts are 0/0/0. No guest runs here.

The previous per-root inventory establishes name membership, not execution
of these instructions. This analysis examines the original Native IR bodies;
it does not transfer their ABI or body properties to AOT by matching names.
Frozen source references below are to kernel c6426300d83284b1a41d6fc039ca20944912e017.

| Callback | Transport and object | Evidence in the printed definition |
|---|---|---|
| ext4_end_io_rsv_work | Stored in an allocated ext4 inode's work member | ext4_alloc_inode: allocation 8, member GEP 92, store 93, returned inode 103–104 |
| wake_bit_function | Stored in a 64-byte stack wait_bit_queue_entry, then exposed through a waitqueue | out_of_line_wait_on_bit_lock: alloca 3, lifetime start 25, store 40, synchronous call 45, lifetime end 46 |
| bit_wait_io | Passed to the wait loop as its synchronous action | jbd2_journal_update_sb_errno: call 47; __wait_on_bit_lock: indirect action call 43 |

The inode work field survives the allocation function's return. Frozen
`fs/ext4/page-io.c:266` separately queues that work member. Existing object
callback observations establish finite inode/dev joins; the excerpt does
not add a new object-instance release journal or code reference.

The wait entry is a different storage lifetime. Its waiter pointer is passed
to `prepare_to_wait_exclusive`, whose retained definition links its list
node under the waitqueue lock. The action parameter in `__wait_on_bit_lock`
is used by the indirect call, with debug uses as well; the printed body does
not store that action parameter in the wait entry. `wake_bit_function` is
the separately stored function pointer.

## Manual normal-return path read

`wait-exits.csv` records three normal-return classes and the retry class,
read manually from `__wait_on_bit_lock.ll.gz`. The nonzero-action block 18
calls `finish_wait` at line 49. If the action result is zero (including no
action call in this iteration) and the bit acquisition succeeds, block 28
calls `finish_wait` at line 79. The PHI at line 53 and tests at 71–83 select
these paths; a zero result with failed acquisition loops again. There is one
IR return at 87. This is a bounded source path argument, not an automatic
path checker, runtime count or a claim about abnormal exits.

`finish_wait` checks both list links and takes the waitqueue lock for removal
when necessary (lines 49–82), then returns at 86. In the captured callback
body, successful wakeup also removes and reinitializes the list node
(`wake_bit_function` 81–94). These operations explain the stack object's
ordinary cleanup protocol under the existing waitqueue locking contract.

List detachment and callback return are different events. These excerpts
do not establish that another CPU has completed every callback instruction
when the waiting call returns. The code owner's lifetime still needs an
in-flight callback lease or a matching quiescence argument. This read does
not demonstrate a failure, manufacture a race, or add a replacement rule.
The existing conservative retention continues to keep published graphs.

## What the retained private-worker trace can identify

The stock workqueue events print the work token with `%p` and the function
with `%ps` (`include/trace/events/workqueue.h:46,100,126`). The retained
Native 2520/AOT 2523 private-worker work strings have the hash-shaped form
`00000000xxxxxxxx`. They are the printed identifiers used for the existing
queue/start/end pairing, not raw addresses from which an entry_set base can
be obtained by subtracting a member offset. Pairing by a printed token also
does not prove that hashes are collision-free.

Existing RSV object joins have a separate completed `__queue_work` entry/
return probe association to raw work/inode/dev fields. Those probes select
RSV callbacks and do not collect raw work fields for the private release
workers. Their current records therefore cannot supply a private worker's
entry_set argument or identify its graph journal. The three complete private
release-worker triples per image remain positive finite dispatch/return
observations; their per-journal identity remains open. A new observation
must preserve that raw-pointer-to-stock-token association explicitly.

All application numbers, the Native 2520 OOM, the suite sampler error, and
the frozen images/settings remain unchanged. Physical reclamation, complete
escape closure and callback composition inheritance remain separate gaps.
