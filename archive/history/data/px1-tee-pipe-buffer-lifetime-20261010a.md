# Duplicated pipe pages and stored methods survive owner close and RCU

Recorded from `results/px1-tee-pipe-buffer-lifetime-20261010a/`. GCC/G++ 13.3.0 build a native module and C++ client; four-vCPU KVM with QEMU 8.2.2 runs Linux 7.1.8-00269-gb809cfaaf37b-dirty #63 SMP PREEMPT_DYNAMIC, built with GNU ld 2.42. No BPF compilation, verifier load or kernel change is tested.

Fresh pipes contain anonymous written bytes or file-backed bytes spliced from a memfd. The client duplicates the buffer with `tee` or writes an independent copy, mutates the source file, then closes the source pipe and file in both orders. Snapshots under the pipe mutex observe page identity, offset, flags, reference count and stored methods. After a completed `synchronize_rcu()` and a scheduled hold, the survivor reads one byte and drains to EOF.

The [cases, snapshots and verdicts](px1-tee-pipe-buffer-lifetime-20261010a.cases.csv) show that tee adds a reference and preserves the original page and methods. Once the original owners close, the survivor retains the last page reference even after the grace period. File-backed tee buffers still carry confirm/release methods and expose the source mutation; independent written copies expose the original bytes. Tee clears the copied buffer's merge flag while retaining its source offset. The designed sequential histories pass; read return and queue removal agree for this ordinary-pipe fixture.

The extract retains its initial host failure from assuming a fixed file-page reference count. Its corrected reading checks the observed baseline and owner-specific changes; see the [reference-count lesson](../../lessons/pipe-page-reference-count-includes-non-pipe-holders.md). It reassembles only the specifically observed clocksource insertions, including a split timestamp, and retains their fragments. Raw is unchanged; the [serial-record lesson](../../lessons/interleaved-serial-records.md) applies.

Current assessment: closing the initial owners and waiting for RCU does not retire an independently queued pipe buffer. This is a concrete page/data/method lifetime observation. Code remains resident throughout; no component publication, code reclamation, migration, concurrent reader or Linux transaction guarantee is tested. Timings include syscalls, instrumentation, scheduling and clocksource disturbances, so they establish no isolated operation cost, general grace-period bound or WK gain.

Storage, date and raw status are in the [index](INDEX.md). Raw is younger than a day and remains retained. No compiler or guest was run in this data review.

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.
