# Corrected occupied-pipe shrink preserves slot and cache evidence

Recorded from `results/px1-pipe-ring-shrink-rejection-20261010b/`. Native GCC/G++ 13.3, GNU ld 2.42 and QEMU 8.2.2 run a module/client in four-vCPU/512-MiB KVM on existing Linux 7.1.8-b809cfaaf37b-dirty #63. [Commands](px1-pipe-ring-shrink-rejection-20261010b.commands.csv) preserve the actual build and guest setup. The corrected output names the spliced input length `queued_chunk_bytes`, separate from warmed snapshot `seed_bytes`; no duplicate-key reconstruction is needed.

The [cases](px1-pipe-ring-shrink-rejection-20261010b.cases.csv) preserve contiguous/wrapped empty rings, warmed anonymous page caches and two actual spliced memfd buffers. Closing the memfd leaves queued page references owned by the pipe. Shrinking to one slot returns EBUSY even for tiny queued bytes; requesting two slots succeeds, replaces the ring and normalizes its indices/accounting. Rejected requests retain the old ring, head/tail, live buffer fields, page/method identities, reference counts, cached pages and accounting through an actual RCU grace period. Transient allocation and accounting rollback follow Linux `pipe.c`; the observer does not measure those intermediate steps.

Drains retain exact byte histories and EOF. Rewrites reuse the first cached page with fresh anonymous-buffer flags and leave the other cache unchanged. The mutex-held observer neither edits fields nor adds page references; recorded integer identities are meaningful only while their objects remain owned. The console's watchdog timeout occurs before module load; this corrected capture needs no interruption repair. Clock observations establish ordering of instrumented windows without isolated cost or clock-accuracy guarantees.

Current assessment: the [producer analysis](../../../experiments/proto/archive/process-versions/pipe-ring-shrink-rejection/analysis.md) and [shrink lesson](../../lessons/px1-pipe-shrink-rollback.md) retain the slot-occupancy and rollback conclusion. This native control supplies no BTF migration, eBPF component replacement, concurrent-writer coverage, allocation/post-copy failure result, wakeup protocol or code-unload evidence.

Storage, date and raw status are in the [index](INDEX.md). Raw retirement follows publication of the analysis and all extracts, subject to age and active-use limits. No compiler or guest ran for this data review.

Reader inspection version: 11. Table format revision: 2. Key-data format revision: 2.
