# Recurrence work on retained continuation programs

**Question:** Does increasing per-record recurrence work from zero to 112 change
which private-step argument order wins, on the same loaded code and shared map?
This follows [interleaved groups](../bpf-private-continuation-interleaved-groups/README.md).

**Setup:** Four groups each load pointer-first/last steps at sizes 4/16 and empty,
from one small ELF: twenty retained objects, one reused `.data` map. Unchanged
C bodies/entries: five arguments, 24-byte private state, returned cursor,
caller index/sum reads, ceilings 64/16. Both workloads use identical shuffled
targets and seeds, target 0 in 57/64 positions plus seven other targets, forward
255-record walk. Only the count is zero or 112. The input shuffle seed is fixed
across cohorts, unlike the preceding harness's unused heavy-input seed.
`cohort` 0/1 selects those counts; native code/data stay fixed, inputs/state reset
outside timing. Four groups keep both workloads and all windows below the CSV limit.

Each of 31 trials runs both cohorts, `cohort=(trial+cohort_position)%2`, and
both group directions, `group_order=(trial+group_order_position)%2`. Groups
visit `(trial+load_position)%4` forward or `(trial+3-load_position)%4` reversed.
Each group runs both window orders: `(trial+position)%8` forward or
`(trial+7-position)%8` reversed, precedence `(trial+load+order_position)%2`.
Four warmups precede each 64-invocation window/control. One BPF entry is attached
at a time, none during native windows; setup, writes, attachment and final checks
are outside measurement. Both cohort and group precedence alternate with parity.

Task hardware perf cycles include user/kernel, exclude hypervisor. Fresh
same-cohort/group/group-direction/window-order/kind controls precede each schedule:
empty native function or getpid through empty raw syscall BPF. Adjusted cost is
`(window-control)/64`; last-minus-first cancels a common control. Work changes
compare matching trial/group/directions/kind, using four actual argument windows.
TSC ticks remain separate. Quartiles are sorted indices 7/23 over 31 trials,
not confidence intervals; all windows/outliers remain.
Clang 18.1.3/LLVM 18, BPF v3, `-O2 -g -fno-jump-tables -fno-strict-overflow`,
same native C/flags; C++ libbpf C API harness. One KVM guest, one vCPU, 4 GiB,
canonical Linux 7.1.8 #10 SMP PREEMPT in place, stock verifier/JIT/budgets;
guest CPU identifies as AMD EPYC 7R12. Clocksource was unobserved (blank).

**Result:** All twenty loads admitted; all use kernel map ID 3. Sixteen real
programs reference that shared map; four empty programs do not. Each real program
has 712 translated slots, 4,119 pointer-first or 4,120 pointer-last JIT bytes.
Paired verifier work is unchanged: size 4 processes 62,540 instructions, 3,202
total/264 peak states; size 16 processes 112,798, 4,675/374. Both limits remain
1,000,000. Entry/step frames are 24 bytes; record/recurrence frames zero.
[Admission](admission.csv), [maps](maps.csv), [stack](stack.csv) and
[functions](functions.csv) retain these measurements. Among 135 functions in
non-reference loads, all 96 recurrence functions, three empties and one step
match load 0 byte-for-byte; 35 other functions differ. Their placement is retained
across workloads. BTF records five physical step arguments, pointer index 0/4;
paired record object code matches ([code](code-comparison.csv),
[signatures](signatures.csv), [BTF](btf-functions.csv)).

The 8,192 native and 8,192 BPF initial final-state checks matched (all counts
0–255, both workloads). All 7,936 timing windows matched their final state after
64 invocations: 507,904 timed invocations and 1,984 fresh controls. No cycle or
TSC adjusted window was negative, and no perf window/control was multiplexed
([checks](checks.csv), [execution](timing-execution.csv)).

BPF median last-minus-first cycles per invocation below use forward group order;
each cell shows forward/reversed window order. Negative favors pointer-last.
Both group directions and all quartiles remain in [paired cycles](paired-cycles.csv).

| Group | Size 4, work 0 | Size 4, work 112 | Size 16, work 0 | Size 16, work 112 |
| --- | ---: | ---: | ---: | ---: |
| 0 | −4.3 / +4.5 | −45.2 / +84.2 | +59.3 / +79.2 | −41.6 / +104.8 |
| 1 | −243.6 / −223.0 | −644.0 / −212.9 | −451.5 / −448.0 | −125.0 / +13.2 |
| 2 | +109.0 / +60.7 | +368.0 / +160.5 | +373.7 / +368.5 | −234.4 / +175.2 |
| 3 | +13.7 / +15.6 | +486.3 / +696.8 | −496.2 / −496.8 | +71.3 / +13.2 |

Workload changes flip 10/32 BPF median signs: nine at size 16, one at size 4.
Yet **all 16 heavy size-16 contrast middle halves contain zero**, versus just
1/16 cheap comparisons. Across both sizes, zero is in 27/32 heavy middle halves
and 11/32 cheap middle halves. Six of 32 paired work-induced contrast changes
exclude zero (five positive, one negative), all size 16; change medians span
−612.2 to +997.6 cycles ([paired work changes](paired-work-change.csv)).
All 32 BPF group-direction contrast-change middle halves contain zero
([group changes](paired-group-order-change.csv)). These descriptive intervals
establish neither a winner nor timing independence.

Native median signs flip in 14/32 comparisons. Its nonzero-middle-half paired
work changes depend on window order: eight size-4 forward-window changes are
negative; eight size-16 reversed-window changes positive. More work adds median
99,059.7–100,395.8 BPF and 103,117.7–105,317.0 native adjusted cycles per invocation;
all corresponding middle halves are positive ([work costs](work-cycles.csv)).
Each invocation adds 28,560 recurrence iterations; these are whole-path changes,
not an isolated price per iteration. BPF-minus-native median gaps are
4,269.7–5,276.1 cheap and −1,120.1–+1,801.5 heavy cycles; 42/64 heavy gap middle
halves span zero ([native gaps](native-gap.csv)). Entry/filter, map, private-state,
syscall and timer costs remain; this is no whole-kernel speed ratio.

**What it teaches:** Retaining code and shared data while changing actual work
can widen argument-order contrasts enough to obscure an apparent cheap-input
ranking. Point-sign flips alone overstate the finding. Changing work also changes
executed paths and history; workload and group precedence share trial parity,
window rotations are correlated, and placement/host scheduling remain. This one
guest cannot separate those causes or select a general compiler argument order.
Final-state comparisons establish no volatile-access history, fault, concurrency,
IRQ/RCU, field-authority or WK admission result. The next question is whether a
longer warmup narrows these heavy-work contrasts on the same retained programs.

**Raw:** `results/proto-bpf-private-continuation-work-count-20261010/`.
This analysis covers the scoped KVM run and host build/code diagnostics; its
28 adjacent CSVs total 964,668 bytes, including every timing window/control.
Compressed sources, logs, timing windows and code remain. Archived scratch
duplicates retire only after analysis/CSVs are pushed; compressed raw remains.
No whole-image batch, product/kernel change or canonical IR/BTF/image copy.

```sh
python3 experiments/proto/archive/loops/bpf-private-continuation-work-count/run.py --out results/proto-bpf-private-continuation-work-count-NEW
python3 experiments/proto/archive/loops/bpf-private-continuation-work-count/extract.py --out results/proto-bpf-private-continuation-work-count-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-private-continuation-work-count
python3 experiments/proto/archive/loops/bpf-private-continuation-work-count/compare-code.py --out results/proto-bpf-private-continuation-work-count-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-private-continuation-work-count
python3 experiments/proto/archive/loops/bpf-private-continuation-work-count/timings.py --out results/proto-bpf-private-continuation-work-count-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-private-continuation-work-count
```
