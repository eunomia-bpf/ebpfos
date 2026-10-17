# A spliced pipe retains the shared page and stored operations

Recorded from `results/px1-spliced-pipe-page-ownership-20261010a/`. GCC/G++ 13.3.0 builds a native module/C++ client; four-vCPU/512-MiB KVM with QEMU 8.2.2 runs existing Linux 7.1.8-00269-gb809cfaaf37b-dirty #63 SMP PREEMPT_DYNAMIC, GNU ld 2.42. No BPF compiler, verifier or JIT runs. The [producer analysis](../../../experiments/proto/archive/process-versions/spliced-pipe-page-ownership/analysis.md) describes actual native splice and copy controls.

A fresh memfd supplies a short or page-sized slice to an ordinary blocking pipe, by copy/write or `splice`. Another small write follows. Under the pipe mutex the native module snapshots buffer/page/operations state, comparing the seed page with the actual source folio; diagnostic references are dropped between snapshots. Mutation controls change the source's first selected byte; close controls close its last descriptor before reading. Source contents and complete pipe byte histories are checked, followed by EOF and an empty final queue.

The [case extract](px1-spliced-pipe-page-ownership-20261010a.cases.csv) shows copied short seeds merging with the target write, while spliced seeds keep a shared, nonmergeable page and require a separate anonymous tail. Source mutation appears in reads of spliced seeds, including after source close; copied seeds retain their original byte. On closing a spliced source, cache mapping disappears while queued offset, length, confirm and release operations survive until consumption. All queued bytes remain readable. Queue removal agrees with the first returned byte here, without packet truncation.

The extract preserves the two exact input-device/watchdog fragments used to reassemble split field names; raw is unchanged. The [serial lesson](../../lessons/interleaved-serial-records.md) applies. Current assessment: bytes and current file flags alone cannot describe shared page storage and stored operation lifetime. This sequential native fixture performs no migration, code unloading, general reclamation/refcount proof or compiled replacement. Timings include native work/scheduling, and copy timing excludes its preceding source read; no fair complete throughput, replacement latency or WK gain follows.

Storage, date and raw status are in the [index](INDEX.md). Raw is younger than a day and remains retained. No compiler or guest was run in this data review.

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.
