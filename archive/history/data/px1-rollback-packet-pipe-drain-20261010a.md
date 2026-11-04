# Packet-pipe rollback removes bytes a short read never returns

Recorded from `results/px1-rollback-packet-pipe-drain-20261010a/`. A native C module and C++ client built with GCC/G++ 13.3.0 run in four-vCPU KVM on Linux 7.1.8-00269-gb809cfaaf37b-dirty #63; GNU ld 2.42 and QEMU 8.2.2 are retained. This is a native pipe experiment, with no eBPF admission or compiler change. The [owner analysis](../../../experiments/proto/archive/runtime/rollback-packet-pipe-drain/analysis.md) describes the executed fixture.

Fresh nonblocking ordinary and packet (`O_DIRECT`) pipes receive module-owned uppercase bytes and another process's lowercase bytes. Socket handshakes fix writer order; both writers finish before rollback, and the receiver starts afterward. Full writes fit the pipe. The fixture injects EIO and restores local generation, counter, status and result fields. It compares draining everything, reading once with capacity equal to the module's write, and a separately executed matched failure before that write.

The [case and verdict extract](px1-rollback-packet-pipe-drain-20261010a.cases.csv) preserves payloads, controls, buffer occupancy, flags, restored state and timing. Full draining removes the other writer's bytes too. A count-limited read can consume the wrong producer's packet; a short packet read removes its uncopied tail, and a positive short return can leave the module's packet queued. A received length matching the control can still contain the wrong bytes. Restoring local fields does not restore the pipe's observed history.

The inherited `discarded_bytes` field measures copied drain bytes. `removed_bytes` measures the independent queue-occupancy difference; `unreported_bytes` is their difference. Those quantities must remain separate. Ordinary writes merge into a buffer, while packet writes retain separate buffers. The extract repairs only the specifically observed input-device, watchdog and terminal-result insertions in its parsing view; retained fragments identify every repair and raw remains unchanged. See the [serial-record lesson](../../lessons/interleaved-serial-records.md) and [packet-pipe lesson](../../lessons/px1-packet-pipe-read-removes-more-than-return.md).

Current assessment: all designed comparisons complete, including deliberate history mismatches. Rollback timings include instrumentation and exclude snapshots, ioctl, process joins and receiver reads; they are no general replacement bound or strategy ranking. No concurrent receiver, partial write, mode transition, code publication, migration or reclamation is tested. This native fixture supplies no Linux transaction guarantee or WK gain.

Storage, date and raw status are in the [index](INDEX.md). Raw is younger than a day and remains retained. No compiler or guest was run in this data review.

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.
