# A second-generation pipe duplicate retains its own future methods

Recorded from `results/px1-tee-descendant-retirement-20261010a/`. GCC/G++ 13.3.0 and GNU ld 2.42 build a native module/client. QEMU 8.2.2 runs four-vCPU/512-MiB KVM on Linux 7.1.8-00269-gb809cfaaf37b-dirty #63 SMP PREEMPT_DYNAMIC. Two resident diagnostic method tables delegate to unchanged Linux pipe methods; no BPF code, verifier/JIT, image change or actual code unload is tested.

Real tee calls duplicate queue 0 into queue 1, then queue 1 into queue 2. Controls rebind the predecessors after both copies, rebind all three afterward, or rebind the predecessors before the second copy. Fresh queues have no concurrent user during separately locked edits. The client mutates/closes the source file, drains and closes both predecessors, completes native RCU, holds briefly, then drains the surviving descendant.

The [cases, snapshots and terminal results](px1-tee-descendant-retirement-20261010a.cases.csv) preserve page references, stored versions and actual method entries. A previously created descendant keeps old confirm/release methods after its predecessors close and grace completes. Rebinding every existing queue, or copying from an already rebound parent, selects new descendant methods. The last queue retains its page and complete source history. No steal method executes, and the raw rows need no serial reassembly.

Current assessment: retirement must follow copies of copies, rather than only initial holders. The [producer analysis](../../../experiments/proto/archive/process-versions/tee-descendant-retirement/analysis.md) and [descendant lesson](../../lessons/px1-tee-descendant-retirement.md) retain this sequential native obligation. Resident code and quiescent edits prove no concurrent publication/reclamation protocol or compiled replacement. Timings include instrumentation, syscalls and scheduling; retained watchdog/outliers have no traced cause and establish no isolated store cost, retirement bound or WK gain.

Storage, date and raw status are in the [index](INDEX.md). Raw is younger than a day and remains retained. No compiler or guest was run in this data review.

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.
