# Non-returning syscall arrivals and task-view lifetime

**Whole-image linked-name union3,098→3,100 (+2)** against the frozen committed
canonical ledger. `__x64_sys_exit` and `__x64_sys_exit_group` now run at their
real syscall entries in both process views. The existing component grows
**26→28 exports per group**,38 retained target graphs/56 bindings; witnessed
names grow18→20. The canonical BusyBox cut grows157→158/1,012 through
exit_group; other cuts stay unchanged. This is a scoped arrival batch, not a
whole-image run or3,100 jointly active functions.
[Arrivals](../../archive/experiments/rt-live/file-exit-data/arrivals.csv), [headline](../../archive/experiments/rt-live/file-exit-data/headline.csv),
[canonical cuts](../../archive/experiments/rt-live/file-exit-data/canonical-cuts.csv).

Both saved bodies previously hit the global tracing-replacement interface's
explicit rejection of a non-returning target. The existing task-view path uses
the checked sleepable syscall domain and a direct syscall-table binding; it
needs no return trampoline. Source bodies,original BTF prototype checks and
reachable-context checks stay intact. The immutable view holds program
references;fork/clone takes a task-owned view lease and final task release drops
it. No per-call lease counter is added. Both arrivals use this existing generic
path,with no native helper,per-function adapter,syscall ordinal,KOperation,
verifier/budget or kernel change. This does not authorize other non-returning
native entry domains such as kthread_complete_and_exit.
[All39 candidate loads](../../archive/experiments/rt-live/file-exit-data/compiled-candidate-admission.csv),
[38 accepted graphs](../../archive/experiments/rt-live/file-exit-data/compiled-admission.csv),
[56 bindings](../../archive/experiments/rt-live/file-exit-data/compiled-bindings.csv).

Thirteen singleton offers retain the previous x86 sync_file_range2−ENOENT
refusal while all12 eligible neighbors bind. Original Linux code below checked
kfunc boundaries stays native at this stage. The two new source bodies rebase
through the existing LLVM/BTF tools from their retained canonical runtime358
image to the same execution image used previously. All37 preceding target
objects,their28 field files,manager and observer remain byte-identical:67
execution inputs. Only two objects/field files and the manifest arrive/change.
[Classes](../../archive/experiments/rt-live/file-exit-data/intake-classes.csv),
[unchanged inputs](../../archive/experiments/rt-live/file-exit-data/unchanged-execution-inputs.csv),
[new inputs](../../archive/experiments/rt-live/file-exit-data/new-execution-inputs.csv).

Each final boot runs32 multithreaded child cases,16 per process group. In16,
the helper calls raw exit;pthread_join completes and the main thread remains
alive before exiting the process. In16,the helper blocks in pause and the main
calls exit_group;both tasks disappear and waitpid reports the expected process
status. The selected compiled pause frame is observed before group exit in
both compiled boots. Child reads/writes use the common inode/OFD;their bytes
persist after exit and the shared cursor stays unchanged. All child writes
finish at an explicit two-worker barrier before either full-file snapshot.
The raw thread's status argument41 is not independently read back;its checked
effect is thread termination with a surviving sibling. Process status17–19 is
observed through waitpid.
[96 receipts across three boots](../../archive/experiments/rt-live/file-exit-data/exit-receipts.csv),
[explicit child entry calls](../../archive/experiments/rt-live/file-exit-data/exit-entry-calls.csv),
[compatibility obligations](../../archive/experiments/rt-live/file-exit-data/compatibility.csv).

The observed boot records **2,941 compiled calls**,including16 exit and138
exit_group calls. Each of the32 explicit child PIDs has exactly one compiled
exit_group hit;the16 thread-only cases each have one raw exit hit. Recorded
BusyBox applet PIDs provide **48 additional exit_group witnesses**,alongside
the48 prior fallocate/fsync/fdatasync calls. New shell PID receipts separately
attribute47 rt_sigsuspend calls,two getuid calls and two exit_group calls to
the two BusyBox shells. Counters identify TGIDs;thread IDs in the lifecycle
receipts separately establish which helper was joined or blocked.
[Per-function calls](../../archive/experiments/rt-live/file-exit-data/per-call.csv),
[BusyBox exits](../../archive/experiments/rt-live/file-exit-data/busybox-exit-calls.csv),
[shell calls](../../archive/experiments/rt-live/file-exit-data/busybox-shell-calls.csv).

Three final separate four-CPU/2GiB KVM boots—native,observed compiled and
probe-free compiled—each pass **7,062 child and16 supervisor checks**,errors0.
Each compiled boot matches7,002 native child observations plus12 table/policy
observations. Sixty common controller receipts are excluded:the prior28 plus32
checks of the deliberately different native/compiled helper frame. Six merge
negatives and four supervisor dispatch controls per compiled boot are separate.
Full ordered-row comparison preserves every repeated exit-case check;none is
collapsed by its repeated label. Both compiled boots retain38 graphs through
the two pending code-restoration states,then release **38→28→0**;380 graph
observations pass. Existing EFBIG/O_APPEND,byte/length inverse,descriptor reuse,
fork-journal and lost-reply checks still pass. Ten manager loads retain
56,389/1,000,000 processed instructions. The unchanged canonical resident-view
reader accepts28 exports,2,941 hits and380 lease checks.
[Arms](../../archive/experiments/rt-live/file-exit-data/arms.csv), [differential](../../archive/experiments/rt-live/file-exit-data/differential.csv),
[excluded controls](../../archive/experiments/rt-live/file-exit-data/control-scope.csv),
[lifetime](../../archive/experiments/rt-live/file-exit-data/compiled-lifetime-counts.csv),
[canonical readback](../../archive/experiments/rt-live/file-exit-data/canonical-reader.csv).

An earlier unpaired compiled diagnostic also passed,but lacked the explicit
pre-snapshot barrier for the new child writes. Its source/binary and complete
KVM output are retained separately and receive no primary native-comparison
credit. The final three boots all use the barrier. The supported supervisor
signal rendezvous from the previous step stays;no timer-dependent wait returns.
[Diagnostic scope](../../archive/experiments/rt-live/file-exit-data/pre-barrier-control.csv).

The oracle boots the same retained L1-enabled **Linux7.1.8#6** separately with
no target programs loaded,not a newly built upstream-stock kernel. Native
exit/credential/file ownership and locking and all kernel layouts stay in
place. These bounded lifecycle checks are not a general compatibility proof,
independent replacement stateful algorithms,arbitrary layout migration or
process-death effect recovery. General PoCs5/6 remain unaccepted with their
closed timebox;the earlier usefulness experiment's scope stays unchanged.
No new timing study runs. New root disassembly is25 JIT instructions versus6
native for each entry,excluding callee execution. Median/tail costs remain
unmeasured;no binding-overhead claim follows from the instruction counts.
[Image](../../archive/experiments/rt-live/file-exit-data/replay-image.csv),
[actual versions](../../archive/experiments/rt-live/file-exit-data/versions.csv),
[disassembly](../../archive/experiments/rt-live/file-exit-data/instructions.csv).

Raw: `results/rt-file-exit-20261018-01/`. Three CRC-checked ZIPs retain the
final inputs/SDK/compiler tools/source IR,all actual output/disassembly,and
the unpaired diagnostic's exact source/binary. The reused image remains at
`results/rt-file-growth-20261018-01/execution-image/`;two current-image
component/field triples remain under this run's artifacts with their sleepable
syscall context. Expanded build/raw duplicates retire after evidence push.
[Archives](../../archive/experiments/rt-live/file-exit-data/archives.csv), [triples](../../archive/experiments/rt-live/file-exit-data/artifacts.csv).

After execution commit `7b780ef1d` was pushed, cleanup removed **2,288 owned
files /37,978,112 allocated bytes summed by path** from the scoped build and
expanded final/diagnostic KVM output and disassembly. This is not net filesystem
reclamation. Three ZIPs pass CRC and all11 retained archive,image and canonical
triple paths keep identical hashes. Archive readback recovers21,186 passing
primary child checks and96 lifecycle receipts. One RT input/toolkit root
remains289 files,190,100,816 logical bytes/191,172,608 allocated path bytes,
under3GB. [Removed](../../archive/experiments/rt-live/file-exit-data/cleanup.csv),
[retained](../../archive/experiments/rt-live/file-exit-data/retained.csv),
[readback](../../archive/experiments/rt-live/file-exit-data/post-retirement-readback.csv),
[remaining tree](../../archive/experiments/rt-live/file-exit-data/remaining-builds.csv).
