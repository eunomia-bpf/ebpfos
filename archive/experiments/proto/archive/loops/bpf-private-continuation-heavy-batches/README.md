# Heavy-work private-step timing batch length

**Question:** After 64 warmups on retained programs and shared data, does timing
16 versus 64 invocations change private-step pointer-first/last comparisons?
This follows [warmup length](../bpf-private-continuation-heavy-warmup/README.md).

**Setup:** Three groups each retain pointer-first/last steps at sizes 4/16 plus
an empty control, fifteen stock-loaded objects sharing one `.data` map.
Unchanged C bodies/entries: five step arguments, 24-byte private state, returned
cursor, caller index/sum reads, ceilings 64/16. Fixed shuffled targets/seeds,
target 0 in 57/64 positions plus seven other targets, forward 255-record walk,
112 recurrence iterations per record. Each real/control window has 64 warmups.
`cohort` 0/1 selects 16/64 timed invocations. Setup/state resets, attachment and
final snapshots are outside timing; native and BPF windows run separately.

Each of 31 trials runs both lengths and group directions; both precedences
alternate `(trial+position)%2`. Groups visit `(trial+load_position)%3` forward or
`(trial+2-load_position)%3` reversed. Each group runs both window directions:
`(trial+position)%8` forward, `(trial+7-position)%8` reversed, with precedence
`(trial+load+order_position)%2`. One BPF raw-syscall entry attaches at a time,
none during native windows. Three groups retain actual per-window repetitions
and all timing extracts under the CSV budget.

Task perf CPU cycles include user/kernel, exclude hypervisor. Fresh same-length/
group/directions/kind controls precede each schedule: empty native function or
getpid through empty BPF. Each adjusted cost is `(window-control)/repetitions`.
Last-minus-first uses that length's raw windows/common control, then divides
by its repetitions. Length-induced contrast change pairs the four windows
within trial; it does not subtract summary medians. TSC ticks are separate.
Middle halves use sorted indices 7/23 over 31 trials, not confidence intervals;
all windows/outliers remain. C++ libbpf C API controller; Clang 18.1.3/LLVM 18
BPF v3 `-O2 -g`, entries also `-fno-jump-tables -fno-strict-overflow`, same native
C/flags. One KVM guest, one vCPU/4 GiB, canonical Linux 7.1.8 #10 SMP PREEMPT
in place, unchanged stock verifier/JIT/budgets. Guest CPU identifies as AMD EPYC
7R12; clocksource was unobserved (blank).

**Result:** All fifteen loads admitted; twelve real programs reference shared
kernel map ID 3, three empties none. Each real program has 712 translated slots,
4,119 pointer-first or 4,120 pointer-last JIT bytes. Size-4 verifier work is
62,540 processed instructions, 3,202 total/264 peak states; size 16 is 112,798,
4,675/374. Paired work stays equal, limit 1,000,000 unchanged. Entry/step frames
are 24 bytes, record/recurrence zero ([admission](admission.csv), [maps](maps.csv),
[frames](stack.csv)). Among ninety non-reference loaded functions, 64 recurrence
functions, two empties and one entry match load 0 bytes; 23 differ, with all
placement retained across lengths ([functions](functions.csv)). Step BTF/IR
arity is five, pointer argument index 0/4; paired record object bytes match
([BTF](btf-functions.csv), [signatures](signatures.csv), [code](code-comparison.csv)).

All 3,072 native and 3,072 BPF initial final-state checks matched (counts 0–255).
All 5,952 timed final snapshots matched after their actual 16/64 invocations:
238,080 timed invocations and 1,488 fresh controls. No negative adjusted cycle/
TSC windows or multiplexed perf/control windows ([checks](checks.csv),
[execution](timing-execution.csv)). Final snapshots do not check every repetition.

Each table row covers twelve group/direction/window-order combinations.
Middle-half width is `q75-q25` of paired last-minus-first cycles per invocation;
the widths shown are medians of those twelve widths. Narrowing compares the
same case between lengths. All cases/quartiles remain in [paired cycles](paired-cycles.csv).

| Code / step size | Narrower at 64 | Median width, 16 → 64 | Contains zero, 16 → 64 |
| --- | ---: | ---: | ---: |
| BPF / 4 | 8/12 | 1,109.6 → 874.6 | 8 → 8 |
| BPF / 16 | 5/12 | 279.4 → 922.9 | 11 → 7 |
| Native / 4 | 8/12 | 4,216.3 → 1,253.3 | 12 → 10 |
| Native / 16 | 8/12 | 4,316.9 → 1,023.1 | 11 → 9 |

Thirteen of 24 BPF comparisons narrow; eleven widen. BPF median argument-order
signs flip in 12/24 cases, native in 5/24. Four of 24 paired BPF length-induced
contrast changes have middle halves excluding zero (two positive/two negative),
all in reversed-group schedules: groups 0/1, size 4 forward windows positive,
size 16 reversed windows negative. All change medians span −1,507.8 to +1,386.2
cycles. All 24 native change middle halves include zero, median changes
−3,259.2 to +4,305.9 ([paired length changes](paired-length-change.csv)).
Twenty-three of 24 BPF group-direction contrast-change middle halves include
zero; all 24 native do ([group changes](paired-group-order-change.csv)).

Absolute BPF adjusted per-invocation changes at 64 versus 16 have positive
middle halves in 39/48 cases, zero in nine, with median changes +735.4 to
+2,083.1 cycles. Native has eleven positive and 37 zero-spanning cases
([length costs](length-cycles.csv)). This whole-path cost is distinct from the
relative argument-order comparison. Remaining entry/filter, map/private state,
syscall and timer costs preclude an isolated JIT-call price or whole-kernel ratio.

**What it teaches:** More timed repetitions narrowed many comparisons, but
changed median signs and widened most size-16 BPF comparisons. Two lengths
establish no stable argument order or universal batch size. Length/group
precedence share trial parity; rotations, warming, predecessors, frequency and
host scheduling remain correlated/uncontrolled. Changed controller flow/group
count and placement preclude attributing cross-guest differences solely to batch
length. Quartiles are descriptive, not confidence intervals or a CPU mechanism.
Final-state matches establish no volatile history, fault, concurrency, IRQ/RCU,
field-authority or WK gain. Per coordinator instruction, this ends the timing
series; subsequent prototypes address actual core verifier limits, then list/
tree writer and construction invariants.

**Raw:** `results/proto-bpf-private-continuation-heavy-batches-20261010/`.
This analysis covers the one scoped KVM run and host build/code diagnostics.
Its 28 adjacent CSVs total 742,393 bytes, including every sample/control and
actual per-window repetitions.
Compressed sources, actual code, logs and all windows remain. Only byte-exact
archived scratch duplicates retire after analysis/CSV push; compressed raw stays.
No whole-image batch, product/kernel change or canonical IR/BTF/image copy.

```sh
python3 experiments/proto/archive/loops/bpf-private-continuation-heavy-batches/run.py --out results/proto-bpf-private-continuation-heavy-batches-NEW
python3 experiments/proto/archive/loops/bpf-private-continuation-heavy-batches/extract.py --out results/proto-bpf-private-continuation-heavy-batches-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-private-continuation-heavy-batches
python3 experiments/proto/archive/loops/bpf-private-continuation-heavy-batches/compare-code.py --out results/proto-bpf-private-continuation-heavy-batches-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-private-continuation-heavy-batches
python3 experiments/proto/archive/loops/bpf-private-continuation-heavy-batches/timings.py --out results/proto-bpf-private-continuation-heavy-batches-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-private-continuation-heavy-batches
```
