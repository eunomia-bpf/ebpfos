# Timer execution evidence

`results/proto-hrtimer-jit-20261013-preflight/` contains the one-function
canonical extraction and successful existing assembly lowering. These host
checks establish build inputs only. The runner uses that leaf and records
its source, plugins, controller, transport and image identity in each attempt.

`results/proto-hrtimer-active-jit-20261013-01/` completes the separate native
KVM guest: 40 scheduled observation runs and 80 uninstrumented stable-snapshot
calls. The unsplit compiled form reports an infinite loop. The first returning
object stops after 189 processed instructions in its read adapter: the
checked `address - base` displacement is recombined into the original
unbounded address register before map-pointer addition. No source entry runs.
This is the existing [checked-operand range-loss trap](../../../../../archive/lessons/px2-guarded-count-range-lost-before-loop.md).

`results/proto-hrtimer-active-jit-20261013-02/` changes only BPF fixture reads
to constant accesses selected by the six actual source field addresses.
`native-reuse.json.gz` records reuse of the completed native evidence after
byte comparisons of the native object/controller and image hash. Both forms
admit and execute. Every pending prefix and final trace agrees with the native
schedule, and complete input images agree after address normalization.
[measurements.csv](measurements.csv) records 438/536 processed instructions,
42/54 total states, the 1,000,000 limit and independently checked globals.

The one-call form exposes both retry phases. The permanently odd controls
exercise 128 actual entries altogether and preserve pending/result state.
Four native final-snapshot controls intentionally disagree with the scheduled
source because migration changed the base while the source retained its old
selection. [native.csv](native.csv) records the distinction rather than
claiming those two executions must agree. The deterministic schedules cover
specified interleavings; they are not a concurrent-memory proof, a live timer
ownership check, performance measurement or a new whole-image admission.
