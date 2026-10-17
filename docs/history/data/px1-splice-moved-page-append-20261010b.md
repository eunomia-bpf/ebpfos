# Moved pipe buffers can append into a page shared with a tee alias

Recorded from `results/px1-splice-moved-page-append-20261010b/`. GCC/G++ 13.3.0 and GNU ld 2.42 build a native module/client; QEMU 8.2.2 runs four-vCPU/512-MiB KVM on Linux 7.1.8-00269-gb809cfaaf37b-dirty #63 SMP PREEMPT_DYNAMIC. There is no BPF compilation, stock admission or code replacement.

Fresh ordinary pipes receive one/seven/full-page seed writes and one/seven-byte tails. Optional `tee` creates an alias before whole-buffer destination `splice` or destination `tee`. Both original descriptors close before a real destination append. Mutex-held snapshots observe each queue's own length, flags, page identity and references. The observer acquires no page reference and retains only an integer original address for comparison with live pages, never a saved-address dereference.

The [cases, snapshots, histories and timings](px1-splice-moved-page-append-20261010b.cases.csv) show whole moves retaining `CAN_MERGE`, while tee destinations clear it. Small moved buffers append in the original page even with a live alias and extra reference. Full-page moves and tee destinations allocate a separate tail page. The alias retains its original queued length and returns seed bytes alone while the destination returns seed plus tail. All designed histories and EOFs match. Shared backing does not merge independently stored lengths or imply exclusive-write permission.

The extract retains the producer's exact serial reassembly fragments and input/watchdog notices; raw stays unchanged. The [serial lesson](../../lessons/interleaved-serial-records.md) applies. The [failed module preparation](px1-splice-moved-page-append-20261010a.md) remains separate.

Current assessment: the [producer analysis](../../../experiments/proto/archive/process-versions/splice-moved-page-append/analysis.md) and [merge-permission lesson](../../lessons/px1-moved-pipe-page-append.md) identify a concrete stored-flag and range obligation for migration. This sequential anonymous-pipe fixture proves no general page-write permission, file-backed behavior, concurrent replacement or RCU code reclamation. Timings include allocation, syscalls, instrumentation, clocks and scheduling; they supply no isolated flag cost, retirement bound or WK gain.

Storage, date and raw status are in the [index](INDEX.md). Raw is younger than a day and remains retained. No compiler or guest was run in this data review.

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.
