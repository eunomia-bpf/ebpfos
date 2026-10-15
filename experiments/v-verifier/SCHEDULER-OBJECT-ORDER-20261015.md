# Earlier checked object interfaces

| Rule | Scheduler PoC group | Changed | Advanced / admitted / lost | Differential |
|---|---:|---:|---|---|
| Infer existing nominal BTF argument requirements before read outlining and callback capture | 6 | 1 (`__wake_up_bit`) | Unmeasured | Pending admission and shared in-place framework |

The existing complete-layout/use analysis now also runs in the early object-argument stage. No inference rule, trust, non-NULL fact, writer permission or runtime instruction is added. The six original instruction bodies compare unchanged with `llvm-diff`; the existing 25 host contract controls, extended for the early ordering, pass. The unchanged writer exclusions remain. [Per-function data](SCHEDULER-OBJECT-ORDER-20261015.csv).

Compiler source `8832b240a` plus the isolated three-line change; borrowed U typed-global image and six saved scheduler inputs from its storage-class diagnostic. These inputs use U's per-root native boundary: this is **host PoC evidence, not scheduler module-cut admission or execution**. WK alone measures the full scheduler cut. Raw: `results/v-sched-object-order-20261015/host-results.json.gz` and hash-checked `checks.tar.gz`, including frozen sources, commands, inputs, paired plugins, outputs and withdrawn drafts. No KVM was launched, and no cycle or differential result is claimed.
