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

## New raw journal observation

The existing optional `--capture-work-function` route now obtains journal
offsets from the frozen image's BTF for these two named private workers.
`journal-layout-native2520.json` independently retains the same offsets from
the existing repair program's archived BTF: entry_set size 392, release work
at 64, retire work at 152, delayed work's work member at 0, and function
pointer at work+24. No inode offset is applied to an entry_set.

Separate `journal_release`/`journal_release_return` and retire equivalents
probe the existing native `__queue_work`, filtering by the actual exported
callback address. Entry records carry raw work, callback, journal count,
code_count, active, published and program-array pointers; return records
carry work and callback. Original stock queue/start/end events stay enabled.
Completed call boundaries can associate the raw work pointer with its stock
printed identifier. Header values are queue-entry observations, not a graph
membership dump, worker outcome or an unchanged-state assertion at return.
Registration failures and missing/mismatched boundaries stay in the raw
record; the observer neither accepts nor refuses a publication.

The independent Native plan is `journal-observation-plan.json`: original
Native 2470 package, existing release 2294 repair, 2 GiB/four CPUs, eleven
30-second segments and ten updates with the same real applications. This
adds a raw-journal observation population, not another performance estimate
or a retry to replace the earlier OOM. The 13,596-byte launch passes the CLI
and BusyBox shell dry run; all 1,697 runtime file references exist. The two
modified source files pass AST parsing. Actual registrations, journal values,
application outcomes and ended worker CC/LD/AR counts await the queued run.

## Completed raw-journal populations

[raw-journal-results.csv](raw-journal-results.csv) records Native 2528 and
AOT 2530 independently. Each has three complete raw queue boundaries
associated with three complete stock release-worker triples. Queue-entry
count/code_count pairs are 614/0, 0/614 and 1/0, with active=0/published=1
in both boots. The recorded program arrays remain pointers rather than
membership dumps; the two 614 values are not pooled into a graph total.
Both boots retain all 800 published candidate programs, while all 42
unpublished candidates are absent at rollback. New private probes enable
with zero errors; private retire-worker events are zero in these captures.

Native records 43/43 successful builds and zero OOM kills. AOT records
42/42 successful builds and one OOM-killed python process; its application
runner and queue return 0. Native's rollback capture has 1251 index rows
and an end-link inventory. AOT has zero rollback index rows, no end-link
inventory and 26 retained rollback files. The victim's argv is not retained.
These facts remain together rather than reducing them to one status.

From AOT's saved raw program-info, BTF and kallsyms, a host read recovers
56 missing alloc function rows, all identical to the live rows. The original
126 serial-derived rows stay unchanged, and recovery does not complete
the missing rollback index/end-link/task/FD/trace-stat observations.
Both original archives, ended worker logs, observed application values,
OOM diagnostics and separate recovered data remain in the per-job reports.

This finite raw-journal collection is finished. It records queue-associated
container bases and header shapes, not private-worker-entry register reads,
full graph journals, global trace coverage, pointer non-reuse, callback
leases or physical reclamation. Full escape closure, callback composition
inheritance and the historical 2472 last-free journal remain separate gaps.
No additional guest repeats this population to improve a status. All four
ended guest/report worker logs have zero CC/LD/AR lines. Paper and settings
stay unchanged.
