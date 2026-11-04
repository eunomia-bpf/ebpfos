# Packet boundaries do not make a rollback drain selective

**Question.** Do packet-mode pipe boundaries prevent a rollback drain from
consuming another producer's output, including its unread packet remainder?

**Setup.** A native module and another process write distinct uppercase and
lowercase payloads to one Linux pipe in both orders. Compare ordinary pipes
with `pipe2(O_DIRECT)` packet pipes. After both writes finish, three methods
drain everything, read only the failed module's byte count, or fail before
its write and drain nothing as a control. All restore four saved local fields;
no retry runs. Three methods × two modes × two orders × lengths 1/7 and 1/5
× two patterns × two repeats give 192 KVM cases. Native buffer snapshots
measure actual bytes removed separately from read returns. The receiver
reads the complete remainder through EOF.

**Result.** Packet mode kept the two writes in two buffers in all 64 two-write
packet cases. It still lost the other producer's output in all 16 reversed-order
count-limited cases. Four one-byte reads removed whole five-byte packets,
dropping 16 bytes beyond their returns. Eight larger requests returned only
the first packet and left the failed module's entire packet queued. All 192
local restores succeeded; 96 final histories differed from pre-write controls.
Across both modes, drains returned 672 bytes but removed 688.

**What it teaches.** Packet boundaries preserve one write's framing here,
but do not select its producer for rollback. A packet read can remove more
queue bytes than its returned count. Counting read returns alone loses that
effect. Native code/state stay resident; no actual switching, BTF migration
or eBPF admission is tested. See [analysis](analysis.md), [CSV](measurements.csv)
and [lesson](../../../../../archive/lessons/px1-packet-pipe-read-removes-more-than-return.md).

**Raw path.** `results/px1-rollback-packet-pipe-drain-20261010a/` retains five
compressed files totaling 33,506 bytes. The first build and KVM run passed.
The adjacent 58,434-byte CSV contains every case, verdicts, totals and three
exact serial reassemblies. The raw console is unchanged. No whole-image
batch ran.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py --probe experiments/proto/archive/runtime/rollback-packet-pipe-drain --out results/px1-rollback-packet-pipe-drain-new
python3 experiments/proto/archive/runtime/rollback-packet-pipe-drain/extract.py --run results/px1-rollback-packet-pipe-drain-new --out /tmp/rollback-packet-pipe-drain.csv
```

Next question: when packet mode changes while a writer sleeps, does its
resumed write keep the original mode or use the current file flags?
