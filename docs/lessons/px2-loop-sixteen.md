# A smaller grouped loop can require more stock verifier work

[Prototype and analysis](../../experiments/proto/loop-sixteen/README.md),
[eight-row CSV](../../experiments/proto/loop-sixteen/results.csv), raw
`results/proto-loop-sixteen-20261010/`. LLVM 18.1.3/O2/BPF v3,
unchanged stock Linux 7.1.8 #10 in one-vCPU/4-GiB KVM.

The [eight-step control](px2-loop-octets.md) retained a proof-work benefit
relative to four steps. Extending the same pure recurrence to sixteen
steps reverses that benefit for one caller ordering. Source count remains
0–63; main group count shrinks 0–7 to 0–3, with 8/4/2/1 remainder handling.
All eight caller-mask/linkage cases loaded and matched 32,768 native cases;
every remainder and nonzero main groups were covered in each case.

Ascending static processed instructions fall 220→192 (12.7%), total/peak
states 20/19→20/18 and maximum states per instruction stays four. Reversed
statics instead process 178→201 (12.9% more), total/peak states rise
17/17→19/19 and the maximum rises two→three. Independently verified globals
process 139→134 (3.6% less), but total/peak states rise 11/11→12/12;
their maximum stays one. No stock limit is reached.

Both optimized forms retain the i32 countdown and five BPF instructions
per continuing main iteration. LLVM folds sixteen scalar steps to one
multiply/add with 64-bit constants. The additional eight-step remainder
branch adds nine callee slots, 37→46; program slots grow 99→108 and JIT
bytes 487→526. Caller bytes match across grouping before relocation;
static/global callee pairs match; loaded callee bytes match emitted.

A smaller main bound does not guarantee less verification work, even when
the continuing iteration has the same instruction count. Larger groups
pay for remainder branches; here the measured proof benefit depends on
caller ordering and linkage. These aggregate counts do not identify an
individual pruning decision or isolate grouping from folded arithmetic
and remainder control flow. Cycles and verification time were not measured.
Real Linux loops additionally require preservation of intermediate stores,
faults, callbacks, exits and ordering. This control adopts no product rule
or WK gain. [AGENTS.md](../../AGENTS.md) and
[design P2–P4 and Measurement](../design.md) own semantic preservation,
unchanged stock limits and evidence scope; LS owns the lesson index.
