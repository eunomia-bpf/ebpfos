# Heavy-work private-step warmup length

**Question:** On retained code and shared data, does increasing warmup from four
to 64 invocations narrow the heavy-work pointer-first/last step comparisons?
This follows [work count](../bpf-private-continuation-work-count/README.md).

**Setup:** Four groups each load pointer-first/last steps at sizes 4/16 plus an
empty control: twenty objects retained, one reused `.data` map. Unchanged C
bodies/entries have five step arguments, 24-byte private state, a returned cursor,
caller index/sum reads and ceilings 64/16. One identical shuffled input walks
255 records forward: 112 recurrence iterations per record, target 0 in 57/64
positions plus seven other targets, fixed seeds. Only pre-window warmup count
changes. `cohort` 0/1 means 4/64 warmups for real windows and fresh empty controls.
Inputs/state reset outside timing; native code/data and all BPF code stay loaded.

Each of 31 trials runs both warmup counts and both group directions, each
precedence `(trial+position)%2`. Groups visit `(trial+load_position)%4` forward
or `(trial+3-load_position)%4` reversed. Each group runs both window orders:
`(trial+position)%8` forward or `(trial+7-position)%8` reversed, precedence
`(trial+load+order_position)%2`. One BPF raw-syscall entry attaches at a time;
none during native timing. Checks, setup and attachment are outside timing.

Task hardware perf cycles include user/kernel, exclude hypervisor. Each schedule
has fresh same-warmup/group/directions/kind controls: empty native function or
getpid through empty BPF. Adjusted cost `(window-control)/64` leaves entry,
filter, map, private-state, syscall and controller costs. Last-minus-first
cancels its common control; the warmup-induced contrast change uses four actual
windows paired within trial. TSC ticks are separate. Sorted quartile indices
7/23 among 31 trials are descriptive, not confidence intervals. No window or
outlier is dropped. Clang 18.1.3/LLVM 18 BPF v3, `-O2 -g`; entries also use
`-fno-jump-tables -fno-strict-overflow`, matching native C/flags. C++ libbpf C API.
One KVM guest, one vCPU, 4 GiB; canonical Linux 7.1.8 #10 SMP PREEMPT in place,
unchanged stock verifier/JIT/budgets. Guest CPU identifies as AMD EPYC 7R12;
clocksource was unobserved (blank).

**Result:** All twenty loads admitted; sixteen real programs reference the one
map, kernel ID 3, and four empties reference none. Each real program has 712
translated slots, 4,119 pointer-first or 4,120 pointer-last JIT bytes. Verifier
work is paired and unchanged: size 4 processes 62,540 instructions, 3,202 total/
264 peak states; size 16 processes 112,798, 4,675/374. Limits remain 1,000,000.
Entry/step frames are 24 bytes; record/recurrence frames zero. See
[admissions](admission.csv), [maps](maps.csv) and [frames](stack.csv).
Among 135 non-reference functions, 96 recurrence functions, three empties and
two other functions match load 0 bytes; 34 differ. Placement stays retained
across warmup settings ([actual functions](functions.csv)). BTF/IR step arity
stays five, pointer at index 0/4; paired record object bytes match
([signatures](signatures.csv), [BTF](btf-functions.csv), [code](code-comparison.csv)).

All 4,096 native and 4,096 BPF initial final-state checks matched over counts
0–255. All 7,936 timed final snapshots after 64 invocations matched: 507,904
timed invocations and 1,984 controls. Zero negative adjusted cycle/TSC windows
or multiplexed perf/control windows ([checks](checks.csv),
[execution](timing-execution.csv)).

The middle-half width is `q75-q25` of each paired last-minus-first distribution.
Each row below covers 16 group/direction/window-order combinations. A narrower
case compares the same combination at 64 versus four warmups. Table widths are
medians of those sixteen widths, cycles per invocation; zero counts report how
many middle halves contain zero. All underlying quartiles remain in
[paired cycles](paired-cycles.csv).

| Code / step size | Narrower at 64 | Median width, 4 → 64 | Contains zero, 4 → 64 |
| --- | ---: | ---: | ---: |
| BPF / 4 | 4/16 | 603.6 → 901.8 | 10 → 6 |
| BPF / 16 | 3/16 | 589.0 → 1,049.2 | 12 → 12 |
| Native / 4 | 13/16 | 1,973.0 → 1,377.3 | 8 → 13 |
| Native / 16 | 14/16 | 2,209.2 → 1,505.3 | 9 → 13 |

Thus **25/32 BPF comparisons widen**, while 27/32 native comparisons narrow.
BPF median argument-order signs flip in 13/32 combinations, native in 26/32.
Narrower distributions did not retain the native point ranking. Four of 32
BPF paired warmup-induced contrast changes have middle halves excluding zero
(two positive/two negative), with all change medians spanning −1,246.6 to
+1,102.1 cycles. Native has thirteen such changes (seven positive/six negative),
median span −2,419.9 to +2,714.7 ([paired warmup changes](paired-warmup-change.csv)).
All 32 BPF group-direction contrast changes span zero through their middle
halves ([group changes](paired-group-order-change.csv)).

Absolute BPF warmup-cost changes have positive middle halves in 43/64 cases,
zero in the remaining 21; median changes range −437.3 to +1,001.3 adjusted
cycles per invocation. Native has eleven positive, nine negative and 44
zero-spanning changes ([warmup costs](warmup-cycles.csv)). Those absolute costs
do not establish a relative argument-order benefit. BPF-minus-native gap middle
halves contain zero in 41/64 short-warmup and 37/64 long-warmup cases
([native gaps](native-gap.csv)); controller/entry/map costs remain.

**What it teaches:** Sixty-four warmups did not generally sharpen these BPF
heavy-work comparisons. Warming is part of the measured execution history;
more calls need not stabilize a relative ranking. Only two counts were tested.
Warmup/group precedence share trial parity, window rotations are correlated,
and host scheduling/frequency, placement and predecessors remain uncontrolled.
These descriptive quartiles are not confidence intervals, an isolated CPU cause,
a universal warmup count or a general argument-order rule. Different placement
and controller flow preclude attributing cross-guest changes solely to warming.
Final-state matches establish no volatile history, fault, concurrency, IRQ/RCU,
field-authority or WK result. A next control can vary timed batch length while
holding warmup length fixed.

The initial post-run timing export was 1,001,995 bytes and failed its CSV-size
assertion. Removing repeated constant recurrence/target/walk columns from
aggregate tables gave 990,514 bytes across 28 CSVs. Those settings remain in
`timing-execution.csv`; every sample/control remains. Original/repaired reporter
snapshots and the actual failed extraction log remain compressed in raw.
Executed C fixtures and C++ controller were unchanged; no guest retry.

**Raw:** `results/proto-bpf-private-continuation-heavy-warmup-20261010/`.
This analysis covers the one scoped KVM run, host build/code diagnostics and
post-run extraction failure/repair. Its 28 adjacent CSVs total 990,514 bytes.
Compressed sources, logs, timing windows and actual code remain. Byte-exact
archived scratch duplicates retire only after analysis/CSVs are pushed;
compressed raw remains. No whole-image batch, product/kernel change or canonical
IR/BTF/image copy.

```sh
python3 experiments/proto/archive/loops/bpf-private-continuation-heavy-warmup/run.py --out results/proto-bpf-private-continuation-heavy-warmup-NEW
python3 experiments/proto/archive/loops/bpf-private-continuation-heavy-warmup/extract.py --out results/proto-bpf-private-continuation-heavy-warmup-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-private-continuation-heavy-warmup
python3 experiments/proto/archive/loops/bpf-private-continuation-heavy-warmup/compare-code.py --out results/proto-bpf-private-continuation-heavy-warmup-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-private-continuation-heavy-warmup
python3 experiments/proto/archive/loops/bpf-private-continuation-heavy-warmup/timings.py --out results/proto-bpf-private-continuation-heavy-warmup-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-private-continuation-heavy-warmup
```
