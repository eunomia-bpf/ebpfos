# A sleeping write uses changed packet flags for its later buffer

Recorded from `results/px1-sleeping-pipe-packet-mode-20261010a/`. A native C module and static C++ client built with GCC/G++ 13.3.0 run in four-vCPU KVM on Linux 7.1.8-00269-gb809cfaaf37b-dirty #63, with GNU ld 2.42 and QEMU 8.2.2. The existing image is read in place. This is native Linux evidence, with no eBPF compilation or verifier attempt.

A fresh blocking pipe writer sleeps either before making progress behind a prefilled page or after writing its own first page. The module observes actual wait-queue membership, interruptible task state and `on_cpu=0`, then checks the same sleeping state after the client changes the shared file's `O_DIRECT` flag. A controlled read releases the first page; the original write resumes and completes without a signal or entry restart. The reader's initial mode stays unchanged.

The [case extract](px1-sleeping-pipe-packet-mode-20261010a.cases.csv) preserves snapshots, byte histories, complete returns, joins, EOF and timings. Existing queued buffers keep their old flags; later tail buffers follow the updated writer file flag. Partial-progress mode changes produce two modes within the same native write. A one-byte packet-tail read discards its remainder, whereas the ordinary tail preserves it for the next read. This reader behavior follows each buffer's mode even when the unchanged reader flag differs.

Current assessment: retaining a call's code version does not freeze later loads from shared Linux objects. Re-entry or migration must preserve its completed prefix and subsequent source reads of live state. Timings include deliberate sleep and scheduling; the fcntl interval is no component-switch bound. No compiled replacement, code/data reclamation or general concurrent-history proof is established. The [owner analysis](../../../experiments/proto/archive/process-versions/sleeping-pipe-packet-mode/analysis.md) and [lesson](../../lessons/px1-sleeping-pipe-packet-mode.md) retain that limitation; there is no WK gain.

Storage, date and raw status are in the [index](INDEX.md). Raw is younger than a day and remains retained. No compiler or guest was run in this data review.

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.
