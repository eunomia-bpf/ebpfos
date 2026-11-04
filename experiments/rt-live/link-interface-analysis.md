# One resident command interface for named linking

The on-demand controller now accepts JSON-lines `link`, `unlink`, `status`,
`rollback` and `link_all` commands. A client supplies function names against
the generated candidate catalog;the runtime loads their actual objects on the
running image and reuses the existing L1 native-entry/prototype/storage/context
checks. Every requested name gets a stage,reason,raw errno and applied flag.
No per-function runtime adapter is added. The command and build recipe are in
[the runtime README](../rt-component-runtime/README.md#named-function-linkunlink-command).
[Implementation](function_link_service.h),[batch integration](ondemand_switch.cpp),
[complete command outcomes](../../archive/experiments/rt-live/link-interface-data/commands.csv).

**Five original functions run together through this interface**:
`__x64_sys_munmap`, `__x64_sys_pause`, `__x64_sys_restart_syscall`, and both
`__x64_sys_sched_get_priority_{max,min}`. Three separate four-vCPU/2GiB KVM
boots—native,observed named linking,and probe-free named linking—pass191 native
workload checks and241 checks in each compiled arm. All191 ordered source-call,
error-path,wait and BusyBox observations match native;the50 extra checks per
compiled arm are cold command/session controls and get no native-equivalence
credit. The observed arm records **45 actual compiled calls across all five
names**. A real child blocks in the compiled pause frame,then returns EINTR;
after rollback it blocks at native pause. BusyBox's fail-fast shell,id and
uname output matches exactly.
[Arms](../../archive/experiments/rt-live/link-interface-data/arms.csv),
[differential](../../archive/experiments/rt-live/link-interface-data/differential.csv),
[per-function calls/cost cells](../../archive/experiments/rt-live/link-interface-data/per-call.csv),
[pause frames](../../archive/experiments/rt-live/link-interface-data/pause-frames.csv).

The client can unlink any owned subset and roll that unlink back. Preparation
checks the entire requested list before changes;eligible entries can proceed
with explicit partial refusals. A command journals each entry's before/after
state. A real second client first links priority-min,then priority-max refuses
with EINVAL because another session owns that binding. The framework queries
actual state and reverses the completed min prefix. The first session's max
binding survives. The refusal remains `runtime_refusal`,stage `switch`,errno-22;
errno alone cannot distinguish a cold entry check from a publication conflict.
All66 named-interface entry-byte observations match in the two compiled boots.
[Entry bytes](../../archive/experiments/rt-live/link-interface-data/entry-bytes.csv),
[contender journal](../../archive/experiments/rt-live/link-interface-data/compiled-contender-journal.csv).

The existing snapshot batch path uses the same executable,authority loader,
compiled manager,L1 binding primitives and shared transition helper. A separate
native/compiled legacy batch pair links these same five entries in one journal,
updates both generations and restores all five. Its complete BusyBox output
matches and its entry-byte checks pass. `link_all` is the named interface's
batch command;agent clients can send the same name commands. The protocol
exercise is a real client of that public interface,not a second linker or an
agent self-evolution result.
[Legacy batch arms](../../archive/experiments/rt-live/link-interface-data/batch-arms.csv),
[differential](../../archive/experiments/rt-live/link-interface-data/batch-differential.csv),
[entry bytes](../../archive/experiments/rt-live/link-interface-data/batch-entry-bytes.csv).

Named selection currently uses independent per-function journals to permit
arbitrary subset removal. Each transition uses Linux synchronized patching and
a following stop-machine visibility point. A multi-name command therefore has
multiple points;it is **not an atomic cutover**. Published graphs stay retained
for suspended frames. Rollback reverses code bindings,not completed effects,
and failed recovery keeps a pending journal rather than accepting more changes.
EOF restores this session and closes its journals;keep the controller/input
pipe alive for ongoing use. The prepared catalog supplies one candidate per
name for the session;this is not arbitrary source compilation or a version
upgrade history. Per-process selection and automatic semantic oracles for
arbitrary argument/object graphs remain later work. No new per-process,
layout-migration,agent-evolution or generalPoC5/6 acceptance is claimed.
[Compatibility obligations](../../archive/experiments/rt-live/link-interface-data/compatibility.csv).

All checks remain on the cold path. Actual entry bytes show the existing direct
jump to the verified native JIT body;there is no source-call invocation gate,
lock,atomic,descriptor lookup or function-name lookup added by this interface.
The removable observer is present only in its named observed arm. **Median/tail
costs remain unmeasured**;no timing study or zero whole-body overhead claim is
made. The same retained L1-enabled Linux7.1.8#6 is booted separately as native
oracle with no targets loaded,not a new upstream-stock image. There is no kernel,
verifier semantics/budget,KOperation or native-helper change. All68 retained
final program logs show the unchanged1,000,000 instruction limit. Descriptor
limits are cold transport resources,sized from the catalog as in the batch path.
[Verifier logs](../../archive/experiments/rt-live/link-interface-data/verifier.csv),
[inputs](../../archive/experiments/rt-live/link-interface-data/execution-inputs.csv).

The frozen WK whole-image ledger is **3,247 linked names;new RT names0**.
These five names were already globally linked;this step supplies the missing
selection interface. Four offered credential wrappers load/verify but refuse
this native-entry context with EOPNOTSUPP,as does a retained reachable-helper
negative control named randomize_page. That control never publishes and is not
an original-body replacement. Together with repeated requests,these produce
seven context refusals across five distinct names in the observed arm. One
unknown native entry,one absent verified candidate and the real publication
conflict are reported separately. Context is the largest refusal class in this
scoped catalog;it stays closed. Reading the first getter's JIT does not show a
reachable helper call and does not identify which other native-context
obligation failed. The kernel currently returns only EOPNOTSUPP;it would be
unsound to remove that check or infer a particular RCU/exception cause from
this errno. No whole-image batch runs and no false admission gain is reported.
[Headline](../../archive/experiments/rt-live/link-interface-data/headline.csv),
[refusals](../../archive/experiments/rt-live/link-interface-data/refusals.csv),
[classes](../../archive/experiments/rt-live/link-interface-data/refusal-classes.csv).

Earlier diagnostics remain outside the final cohort. Two initial named boots
have three failed checks:the new launcher omitted BusyBox's /bin/sh link,and
the contention expectation assumed EBUSY rather than the actual EINVAL. Two
legacy launches omit /tmp,preventing their marker protocol from completing;
they are stopped and get no execution verdict. The next provisional cohort
also invokes chrt,which this BusyBox build lacks;its shell masks the first
command's failure. That BusyBox claim is withdrawn. The final workload uses
supported applets under sh -ec,and all five final boots are rerun with the
correct launch/setup. Two earlier cold probes only establish offered-load/link
outcomes,not functional differentials or ordinary-call cost. None of these
failures is reclassified as a compiler or verifier failure.
[Initial failed checks](../../archive/experiments/rt-live/link-interface-data/initial-failed-checks.csv),
[launch and workload scope](../../archive/experiments/rt-live/link-interface-data/host-and-launch.csv).

Raw: `results/rt-link-interface-20261018-01/`. Compressed replay inputs include
the final source/SDK closure,controller/manager/observer,all selected objects
and authority tables,client/workload and recipes. Raw outputs retain every
final and earlier completed guest,initial incomplete serial/command receipts,
and differing initial/provisional binaries and sources. The unchanged execution
image remains at the cited retained path. Expanded owned duplicates retire only
after this analysis and CSVs are pushed.
[Archives](../../archive/experiments/rt-live/link-interface-data/archives.csv),
[image](../../archive/experiments/rt-live/link-interface-data/replay-image.csv).

After execution commit `a5b14badc` reached origin/main,cleanup removed **2,497
owned expanded files /85,032,960 allocated bytes summed by path**. This is not
net filesystem reclamation. Four replay ZIPs pass CRC;all six retained archive
and image paths keep identical hashes. Archive readback recovers673 passing
final named/native checks,the two passing legacy batch arms,45 observed calls,
all24 compiled command responses,and all three initial failed checks. The two
incomplete launches and uncredited provisional workload remain archived. One
RT toolkit/input root remains289 files,190,100,816 logical bytes/191,172,608
allocated path bytes,under3GB.
[Removed](../../archive/experiments/rt-live/link-interface-data/cleanup.csv),
[retained](../../archive/experiments/rt-live/link-interface-data/retained.csv),
[readback](../../archive/experiments/rt-live/link-interface-data/post-retirement-readback.csv),
[initial failures](../../archive/experiments/rt-live/link-interface-data/initial-post-retirement-failures.csv),
[remaining tree](../../archive/experiments/rt-live/link-interface-data/remaining-builds.csv).
