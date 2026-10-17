# Completion retry repairs fields but repeats pipe output

Recorded from `results/px1-completion-retry-pipe-effect-20261010a/`. A GCC/G++ 13.3.0 native module and C++ client execute in a four-vCPU KVM guest, Linux 7.1.8-00269-gb809cfaaf37b-dirty #63, GNU ld 2.42 and QEMU 8.2.2. A gated producer holds an original request pointer. Publication either keeps it, redirects completion alone, or explicitly reloads the whole selected request before writes and signaling. A fresh Linux pipe per case supplies a real non-idempotent native effect.

The [outcome extract](px1-completion-retry-pipe-effect-20261010a.outcomes.csv) keeps exact received bytes through EOF and matched unchanged controls. Notification-only redirection wakes the consumer while its selected status/result remain stale. The fixture's explicit retry then repeats an already-completed full pipe write. Final selected status and returned length agree with controls, but the receiver observes two identical outputs. Unchanged ownership and whole-request reload preserve one output. Passing verdicts include deliberate duplication; successful final fields do not establish equivalent effect history.

The producer [analysis](../../../experiments/proto/archive/runtime/completion-retry-pipe-effect/analysis.md) retains module/client verdicts, ordering and timestamps. Its existing extractor reproduces only the two observed inserted kernel messages in a parsing view and records those full fragments in the CSV. Original console remains unchanged; no missing number is supplied. The watchdog notice stays recorded, and one physical-line extraction failure is not a second guest run. The [serial lesson](../../lessons/interleaved-serial-records.md) and [effect lesson](../../lessons/px1-completion-retry-pipe-effect.md) explain these boundaries.

Current assessment: restarting from stale replacement status can repeat completed external effects even when later fields look repaired. Native completion and pipes are controls, not defective subsystems. This tests an invented retry rule with resident identical request layouts, no partial I/O, concurrent publication, waiter transfer, rollback, deduplication, reclamation or weak-architecture proof. Timings include scheduling and instrumentation; no eBPF compilation, stock admission or general replacement protocol follows.

Storage, date and raw status are in the [index](INDEX.md). Raw is younger than a day and remains retained. No compiler or guest was run in this data review.

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.
