# Local rollback cannot erase a pipe reader's consumed prefix

Recorded from `results/px1-rollback-consumed-pipe-20261010b/`. A GCC/G++ 13.3.0 native module and C++ client run in a four-vCPU KVM guest, Linux 7.1.8-00269-gb809cfaaf37b-dirty #63, GNU ld 2.42 and QEMU 8.2.2. Each case saves request fields, stages diagnostic generation/counter/status/result changes and either writes a fresh pipe or fails before the write. A separate child consumes none, one byte or the whole payload, acknowledges that observation, and parks before the controller injects EIO and restores the fields.

The [outcome extract](px1-rollback-consumed-pipe-20261010b.outcomes.csv) preserves exact early, discarded and complete byte sequences through EOF, timing intervals, final state and matched pre-write controls. Restoring fields alone leaves original output and the whole-payload retry, giving two copies. Draining unread bytes first removes only the remaining suffix: no-consumption cases match a single-copy control, while consumed prefixes remain in the reader's memory and precede the retry. All final local fields can match while the external history differs. The pre-write failure controls produce one copy.

The producer [analysis](../../../experiments/proto/archive/runtime/rollback-consumed-pipe/analysis.md) and [rollback lesson](../../lessons/px1-rollback-consumed-pipe.md) bound this observation. The reader is parked during drain, there is one writer, pipe files remain referenced through retry, and the child closes its inherited writer before reading. There is no short successful I/O or capacity block. Timings include instrumentation and selected native work, excluding handoffs; they establish no component-switch latency bound.

The existing extractor removes only the observed watchdog message inserted into the retry timestamp from its parsing view. Both number fragments already exist; its exact inserted text is retained in the CSV and no missing field is supplied. The original console stays unchanged. An initial extraction failure is not a second guest run; the [serial lesson](../../lessons/interleaved-serial-records.md) applies. The earlier client [build failure](px1-rollback-consumed-pipe-20261010a.md) remains separate.

Current assessment: local state restoration and unread-output compensation do not undo already consumed effects. Native pipes are controls, not a transactional subsystem. This fixture does not test concurrent readers during drain, other writers, publication of replacement code, type migration, reclamation or a general rollback protocol. It supplies no eBPF compilation, stock admission or WK gain.

Storage, date and raw status are in the [index](INDEX.md). Raw is younger than a day and remains retained. No compiler or guest was run in this data review.

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.
