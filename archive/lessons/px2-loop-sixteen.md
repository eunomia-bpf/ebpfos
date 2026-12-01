# A smaller grouped loop can require more stock verifier work

Shrinking a bounded loop's main iteration count does not guarantee less stock verifier work. Larger folded groups introduce remainder paths, and their effect can reverse across otherwise similar callers.

## What happened

On 2026-10-10 [c105bcc5](https://github.com/eunomia-bpf/ebpfos/commit/c105bcc5) published the
[Prototype and analysis](../../experiments/proto/archive/loops/loop-sixteen/analysis.md),
[eight-row CSV](../../experiments/proto/archive/loops/loop-sixteen/results.csv), raw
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

## Root cause

A smaller main bound does not guarantee less verification work, even when
the continuing iteration has the same instruction count. Larger groups
pay for remainder branches; here the measured proof benefit depends on
caller ordering and linkage. These aggregate counts do not identify an
individual pruning decision or isolate grouping from folded arithmetic
and remainder control flow. Cycles and verification time were not measured.
Real Linux loops additionally require preservation of intermediate stores,
faults, callbacks, exits and ordering. This control adopts no product rule
or WK gain. [CONTRIBUTING.md](../../CONTRIBUTING.md) and
[design P2–P4 and Measurement](../../docs/design.md) own semantic preservation,
unchanged stock limits and evidence scope; LS owns the lesson index.

## Options and trade-offs

Eight-step grouping is smaller and cheaper for the reversed static arrangement; sixteen-step grouping is cheaper in processed work for ascending statics and independent globals but adds nine slots/39 JIT bytes. Selecting by main bound alone misses that trade-off. Native final-value equality is sufficient only for this pure recurrence; generic Linux grouping must preserve stores, faults, exits and ordering. Representative caller controls cost testing effort and support [Design P2–P4/P9](../../docs/design.md), without changing verifier limits. No runtime or verification-time result was measured.

## Decision and rule location

The prototype records the reversal without claiming a general grouping rule. [Design Verification/Measurement](../../docs/design.md) owns actual stock results and measured gain; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest limitations. The aggregate data do not establish an individual pruning cause.

## Notice it early

Hold caller bytes constant and compare both mask orders and global checks. Record remainder code and every cost counter while covering all sixteen remainders. A reduced continuing loop count needs actual stock feedback before being called cheaper.

## Related lessons

[Eight-step grouping](px2-loop-octets.md), [quartets](px2-loop-quartets.md), [static helper bounds](px2-shared-call-loop-bounds.md), [odd-step placement](px2-paired-odd-placement.md).
