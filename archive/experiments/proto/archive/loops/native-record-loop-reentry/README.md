# Native direct-call re-entry for the record loop

**Question:** How much do direct calls and saved continuation state cost when
splitting the record-pointer loop whose [BPF bound 44 exhausted work](../bpf-loop-record-static-eleventh-group/README.md)?
This isolates native re-entry rather than the syscall/tracepoint trigger used
by the [earlier recurrence prototype](../../../../../../experiments/proto/archive/loops/loop-shapes/analysis.md).

**Setup:** C implementations of one uninterrupted loop and steps of 1, 4, 16
or 40 visits, called directly by a native runtime loop. A 24-byte stack object
holds sum, cursor, record index and end count (20 meaningful bytes plus padding).
Each step keeps working values in locals and saves them on return. All forms
use the same static pointer dispatcher and eight separately compiled recurrence
bodies. Inputs retain volatile recurrence writes and command-driven record
walking. This changes the loop organization from the preceding grouped BPF
fixture; it is not a timed execution of that rejected object.

Clang 18.1.3, native `-O2 -g -fno-jump-tables -fno-strict-overflow`, no LTO.
One completed one-vCPU, 2-GiB KVM guest, pinned to guest CPU 0, boots canonical
Linux 7.1.8 #10 in place. CPU: AMD EPYC 7R12 48-Core Processor.
No BPF loads, kernel/product edits, budget changes or whole-image batch.

**Result:** [Checks](checks.csv)/[execution](execution.csv): all 20,480 final
results and 704,016 step boundaries match the independent single-visit oracle.
Counts 0–255, recurrence counts 0/112, two distributions dominated by targets
0/7 and four command patterns are covered. At boundaries, cursor/index/sum,
end count, observed value and unchanged inputs/commands/count are checked.
Zero visits issue no step call; partial final steps are checked.

[Timings](timings.csv) contain 48 workloads at counts 44/128/255, five forms,
21 rotating-order trials and 128 loops per sample: [5,040 samples](samples.csv).
Hardware cycles count userspace only; each absolute measurement subtracts its
empty bracket, and extra cost pairs forms with the uninterrupted loop in the
same trial. All reported enabled/running durations match; no PMU scaling.
TSC ticks are retained separately, not labeled CPU cycles. For 44 visits,
forward commands and target-0-heavy inputs:

| Visits per step | Body entries | Cycles, recurrence count 0 | Paired extra cycles | Cycles, recurrence count 112 | Paired extra cycles |
|---:|---:|---:|---:|---:|---:|
| uninterrupted | 1 | 474.6 | 0 | 17,996.7 | 0 |
| 1 | 44 | 994.0 | 518.2 | 18,671.5 | 670.4 |
| 4 | 11 | 702.0 | 222.8 | 18,232.2 | 229.7 |
| 16 | 3 | 510.8 | 37.1 | 18,193.3 | 180.9 |
| 40 | 2 | 536.5 | 64.1 | 18,093.1 | 88.2 |

These are medians per complete loop; paired medians need not equal differences
of individual medians. “Body entries” counts the uninterrupted body or bounded
step calls, excluding the step runtime's outer wrapper. [Overview](overview.csv)
retains the range of workload medians; some cheap larger-step forms have negative
paired differences. No samples are removed. Code organization, branch behavior,
fixed placement and uncontrolled host scheduling/frequency remain in the result;
extra cycles are not a universal call latency or statistically established bound.

[Code](code.csv) confirms each runtime directly calls its step, with no indirect
calls in the measured loop. The uninterrupted function is 135 bytes; each step
runtime is 103 bytes. Step 1 is 172 bytes; steps 4/16/40 are 181 bytes. All call
the same 91-byte dispatcher; each recurrence is 425 bytes. The batch selector
calls indirectly once per batch, outside the repeated direct-call loop.

**What it teaches:** One-visit continuation is costly for cheap work; larger
steps can amortize state save and calls. Fewer entries alone do not guarantee
lower cost: 40 visits was slower than 16 for the cheap example. This native
fixture preserves measured arithmetic progress across returns, without syscall
trigger cost. It establishes no BPF step admission/JIT cost, source-level Linux
lowering, lock/IRQ/RCU continuation safety, concurrency or intermediate-effect
proof. The next question is whether a stock-admitted BPF step can retain this
variable continuation state and what changes its verification work.

**Raw:** `results/proto-native-record-loop-reentry-20261010/`. This analysis and
adjacent CSVs (382,209 bytes total) cover two guest attempts, one completed measurement.
[Attempts](attempts.csv) records the first boot's `/init` error -13: copying
BusyBox with `copyfile` lost executable mode. Explicit 0755 guest-file modes
repaired packaging, and the same benchmark binary completed on retry. First
serial output, original runner and exact failed guest root/initramfs remain
compressed, alongside the successful output, sources, compiler diagnostics,
disassembly, executable and archived scratch. Compressed raw is retained;
only byte-exact archived scratch is removed after this report and CSVs are pushed.

```sh
python3 experiments/proto/archive/loops/native-record-loop-reentry/run.py --out results/proto-native-record-loop-reentry-NEW
python3 experiments/proto/archive/loops/native-record-loop-reentry/extract.py --out results/proto-native-record-loop-reentry-NEW --csv-dir archive/experiments/proto/archive/loops/native-record-loop-reentry
```
