# Sharing a volatile group reduces proof work but grows text

**Question:** Does outlining a whole sixteen-step group reduce call
frequency while retaining the code-size and global proof-work benefit?

**Setup:** Eight programs: shared single-step/shared group × ascending
caller masks `[65,67,71,79,87,95,111,127]` or reversed masks × static/global
linkage for all retained functions. Count remains `n & 127`; the main
loop has 0–7 sixteen-step groups and identical 8/4/2/1 remainder handling.
The baseline calls `step` sixteen times per main iteration. The alternative
calls `group16` once; it inlines sixteen updates. Both retain the same
single-step helper for remainders. Each unsigned update
`x = x * 1664525 + 1013904223` writes the
volatile `data.observed` field at offset 32 in a 40-byte map value.
The recurrence has two 64-bit arguments and a 32-bit countdown; all
retained functions are noinline, loop unrolling disabled. Bounds are toy
semantics. The baseline repeats [the previous outlined-step control](../loop-volatile-outlining/analysis.md).

LLVM 18.1.3/O2/BPF v3, ordinary BTF; unchanged stock Linux 7.1.8 #10
in one-vCPU/4-GiB KVM. A C++ libbpf loader attaches to raw `sys_enter`,
invokes getpid and compares against a native single-step fixture with the
same volatile writes. Identical inputs cover small and large complementary
counts/selectors, eight selectors and four seeds.

**Result:** All eight loaded and matched **65,536 native comparisons**
(8,192 each), including result, final `observed` and unchanged inputs.
Every case reaches count 127, includes 4,096 counts above 63 and 552 zero
counts retaining the all-ones field sentinel, and covers every remainder
and main group count. Summed native steps are 359,424 per case.

| Linkage / caller masks | Processed instructions, step → group | Total / peak states | Maximum states/instruction |
|---|---:|---|---:|
| Static / ascending | 2,306 → 1,221 | 227/224 → 46/46 | 7 → 4 |
| Static / descending | 1,831 → 943 | 135/135 → 39/39 | 7 → 3 |
| Global / either | 409 → 250 | 45/45 → 19/19 | 1 → 1 |

Processed work falls **47.1–48.5%** for statics and **38.9%** for globals;
total/peak states also fall. No stock limit reached (processed limit
1,000,000). Saved level-one logs name only the last checked global, `step`;
these are whole-load verdicts, not a named admission inventory.
[Attribution lesson](../../../../../archive/lessons/global-verification-attribution.md).
`rc=0` establishes success despite stale saved errno 22.

Recurrence slots shrink **83→53**, but adding a **52-slot** group helper
while retaining the **seven-slot** step grows combined helper slots
**90→112**. Emitted/translated programs grow **152→174 slots** (14.5%)
and JIT text **727→907 bytes** (24.8%). Entry bytes match across styles
and linkage before relocation, with 62 slots and one recurrence call.
Compared with the earlier all-inline control's 185 slots/993 JIT bytes,
group outlining still saves **5.9% program slots / 8.7% JIT text**; global
processed work is 250 versus that control's 519. This comparison uses the
preceding published run, not a third style executed in this run.

IR/BPF retain **31→16 recurrence call sites**: fifteen remainder calls
plus one group call. The group has sixteen volatile store sites; the
single-step helper retains one. Both countdowns/backward loops remain.
A continuing group iteration follows five recurrence instructions plus
the group's 51 instructions, versus 35 plus sixteen six-instruction steps
in the baseline (64-bit address loads occupy two BPF slots). Main groups
now use one helper call/map load instead of sixteen. This is emitted-code
accounting, not measured cycles or retired instructions.

For the exercised counts, source helper-call totals fall **359,424→59,904**
per case: 19,968 group calls plus 39,936 remainder step calls, sixfold fewer.
The maximum per trigger falls **127→22**. These counts follow the inputs
and source structure; no dynamic call/store event counter was added.
Cycles and verification time remain unmeasured.

Kernel-reported function offsets, with names resolved through the object's
BTF, are `entry,recurrence,step` at
`[0,62,145]`, or `entry,recurrence,group16,step` at `[0,62,115,167]`.
All loaded sizes match named emitted functions and every public call's
subprogram ID agrees with its short relative offset. Static/global ELF
helper layouts and relocations differ; the CSV records byte equality as
false. The reader uses [the stock dump format](../../../../../archive/lessons/px2-public-call-dump.md).

**What it teaches:** Sharing a larger effectful body amortizes direct-call
and map-load work and reduces proof work here, while growing text relative
to sharing each step. It retains some size/proof benefit versus all-inline
code, with no measured runtime speed claim.
[Lesson](../../../../../archive/lessons/px2-loop-volatile-outlining.md#px2-loop-volatile-group-outlining).
Final values and emitted stores do not establish complete store sequences,
fault behavior, concurrent observers or Linux/WK admission gains.

**Data/raw:** [results.csv](results.csv), eight rows/7,735 bytes, records
verdicts, proof counts, sizes, calls/stores, named loaded layouts and count
coverage, separating source call accounting from measured comparisons.
[results/proto-loop-volatile-group-outlining-20261010/](../../../../../results/proto-loop-volatile-group-outlining-20261010):
~6.0 MiB compressed sources, commands, IR, objects/disassembly, KVM
serial/archive, verifier logs, translated BPF, comparisons and audit.
Build originals remain until analysis/CSV and lesson push; compressed
evidence remains thereafter. Canonical inputs read in place; no whole-image
run and no product changes.

```sh
python3 experiments/proto/archive/loops/loop-volatile-group-outlining/run.py --out results/proto-loop-volatile-group-outlining-NEW
python3 experiments/proto/archive/loops/loop-volatile-group-outlining/extract.py --out results/proto-loop-volatile-group-outlining-NEW --csv experiments/proto/archive/loops/loop-volatile-group-outlining/results.csv
```

**Next:** Do inline, per-step and per-group versions differ in cycles on
identical inputs in KVM?
