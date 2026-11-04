# Calls whose wall time includes task suspension

Two functions marked unpriced by the non-suspended body table do have matching
real-call inputs across task suspension. This readback exposes those observations
separately; it adds no new execution or uninterrupted body-price credit.
Fifteen classes come from the existing expanded native/compiled KVM comparison.
[Every class](suspended-classes-00.csv), [separate protocol/repeat costs](suspended-functions.csv).

| Function | Repeat | Classes | Native / compiled wall-span median |
|---|---|---:|---:|
| cpuhp_kick_ap | 0 | 6 | 11.915 / 7.704 ms |
| cpuhp_kick_ap | 1 | 6 | 8.443 / 4.409 ms |
| preempt_schedule_irq | 0 | 3 | 6.474 / 1.260 ms |

The first source function waits during CPU hotplug; the second schedules from
an interrupt return. Their elapsed entry-to-return clocks include waiting for
other work and running other tasks. These are sampled wall latencies, not time
spent executing the function, compiler speedups or isolated binding costs.
Inputs match scalar words and pointer NULL states within the same job/window,
CPU, run order and suspension class. They do not match scheduler queues, remote
CPU progress, pending interrupts or mutable kernel objects. The absent second
preempt_schedule_irq comparison stays absent rather than receiving a zero price.

The reader groups each protocol and repeat separately and consumes only the
already retained matched-class CSVs, preserving native/compiled sample counts,
input words and result ranges. Its exact input CSVs and source are frozen in
`results/u-overhead-arrivals-20261019/suspended-inputs.zip` (CRC checked); the
original execution evidence is
`results/u-overhead-scale-20261019/supplement-v2/`. Both extracted CSVs replay
byte-for-byte; [readback checks](../scale-kernfs/readback.csv). No clock, workload,
compiler, verifier or source annotation changes, and no additional KVM boot is
claimed. The coverage table now labels these two as common classes only across
suspension. Its 187 non-suspended functions and two additional suspended-only
functions give 189/266 with some matching observed span, kept as separate kinds
of cost. The target of measured costs for all 266 remains incomplete.
