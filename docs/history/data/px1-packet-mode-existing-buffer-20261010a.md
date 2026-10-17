# Existing pipe buffers retain their mode after writer flag changes

Recorded from `results/px1-packet-mode-existing-buffer-20261010a/`. A native C module and C++ client built with GCC/G++ 13.3.0 run in four-vCPU KVM on Linux 7.1.8-00269-gb809cfaaf37b-dirty #63 SMP PREEMPT_DYNAMIC; GNU ld 2.42 and QEMU 8.2.2 are retained. This is native pipe execution, with no eBPF compilation or verifier load. The [producer analysis](../../../experiments/proto/archive/process-versions/packet-mode-existing-buffer/analysis.md) describes the executed fixture.

Fresh blocking pipes are seeded in ordinary or packet mode. After a buffer snapshot under the pipe mutex, the writer changes its own `O_DIRECT` flag with `F_SETFL` and writes another payload that fits without sleeping. The reader's flags remain fixed. The writer closes before a short or large first read, another snapshot and draining to EOF.

The [case extract](px1-packet-mode-existing-buffer-20261010a.cases.csv) preserves payloads, old/new buffer flags, copied and removed bytes, verdicts and syscall timings. Ordinary seed buffers with spare page capacity merge the new write even after packet mode is enabled. A full page cannot merge and a new tail buffer uses current writer mode. An old packet buffer cannot merge and retains its packet boundary after packet mode is disabled. A large read can span an ordinary seed into a packet tail, while a packet at the front returns only that packet before a queued ordinary tail. Short packet reads remove uncopied seed bytes; queue removal and returned length remain separate quantities.

The extract repairs only the two specifically observed input-device/watchdog insertions in its parsing view, retaining their fragments; raw stays unchanged. See the [serial lesson](../../lessons/interleaved-serial-records.md) and [buffer-mode lesson](../../lessons/px1-packet-mode-existing-buffer.md).

Current assessment: mode belongs to existing buffers as well as the file's current flags. All designed sequential histories pass; this is no concurrent replacement, migration or Linux transaction guarantee. Syscall timings include allocation/copying and guest scheduling, with retained outliers; they establish no isolated flag-change cost, throughput ranking or WK gain.

Storage, date and raw status are in the [index](INDEX.md). Raw is younger than a day and remains retained. No compiler or guest was run in this data review.

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.
