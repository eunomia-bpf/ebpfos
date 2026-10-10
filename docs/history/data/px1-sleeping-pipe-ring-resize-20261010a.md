# Sleeping pipe resize fails its final native-write check

Recorded from `results/px1-sleeping-pipe-ring-resize-20261010a/`. [Commands](px1-sleeping-pipe-ring-resize-20261010a.commands.csv) retain the GCC module and G++ C++17 client build, then a four-vCPU/512-MiB QEMU 8.2.2 KVM run using existing Linux 7.1.8-b809cfaaf37b-dirty #63. Frozen `first-failed-probe.c.gz` and `first-failed-client.cpp.gz` describe a kernel thread performing one real `kernel_write` while userspace fills and resizes its pipe. The test attempts rejected shrink, same-size replacement and growth with no prior progress or partial prior progress; later intended inputs were not completed here.

The [failure record](px1-sleeping-pipe-ring-resize-20261010a.failure.csv) preserves the exact kernel notice interrupting `one-native-write` across serial lines and the failing guest exit. Only that exact notice is removed to recover the stage, following the [serial lesson](../../lessons/interleaved-serial-records.md). The frozen client checks call/return counts, full write result and accumulated errors after JOIN; the module also accumulates joined wait/completion errors. No failing subpredicate or actual write result was printed. Saved errno 16 can remain from the earlier expected EBUSY resize; it is not an identified kernel-write failure or an open failure.

Current assessment: this is an executed native diagnostic failure, with no completed workload table, demonstrated resume correctness, restart boundary or eBPF replacement conclusion. The first failed sources remain distinct from later producer repairs. Raw remains on a documented hold pending the producer's completed assessment; no later success is retroactively assigned to this attempt.

Storage, date and raw status are in the [index](INDEX.md). Raw retirement follows publication of the analysis and all extracts, subject to age and active-use limits. No compiler or guest ran for this data review.

Reader inspection version: 11. Table format revision: 2. Key-data format revision: 2.
