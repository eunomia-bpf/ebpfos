# Three-visit grouping lost the verifier's count relations

Reducing source loop iterations did not improve stock admission: the new
quotient/remainder form encountered a map-bound rejection first.

## What happened

On 2026-10-10, [50d63f24](https://github.com/eunomia-bpf/ebpfos/commit/50d63f24db223f47df76aa74d5d25fe5fc5737f0)
published the six-entry comparison and its adjacent CSVs.
The [three-visit prototype](../experiments/proto/archive/loops/bpf-loop-three-visit-groups/README.md)
compares paired versus three-visit explicit-pointer command walks at bounds
34/35/36 under `-fno-strict-overflow`. Three-visit entries run a one/two-visit
remainder first, then `records / 3` countdown groups; all source visits and
volatile effects remain in order. Clang 18.1.3/LLVM 18 compiles BPF v3; one real
KVM guest runs unchanged stock Linux 7.1.8 #10 verifier/JIT/budgets.

Paired controls reproduce 34/35 admission at 948,671 processed instructions,
then bound-36 work-limit rejection at 1,000,001. All three-visit entries reject
after 7,502 processed instructions, total/peak states 120, maximum per instruction
4: `invalid access to map value, value_size=6424 off=6424 size=1`.
The work budget remains 1,000,000. Lower work here reflects a different failure,
not a proof-cost improvement.

All 1,136 admitted BPF checks and 3,456 separate native checks match an independent
oracle. Triple BPF never executes; native triples cover all valid counts and
remainder classes. Final snapshots establish bounded checks, not all volatile
writes, concurrency, faults or Linux equivalence. No cycles or re-entry cost.

Raw: `results/proto-bpf-loop-three-visit-groups-20261010/`; the linked report and
adjacent CSV retain key data and cite the preceding control's raw. Compressed
compiler output and complete stock logs remain. No whole-image batch or WK gain.

## Root cause

[Saved code and traces](../experiments/proto/archive/loops/bpf-loop-three-visit-groups/loop-code.csv)
show an optimized `udiv i8` and ordinary emitted `w8 /= 3`. The source's combined
nonzero/maximum guard refines a separate masked/biased 64-bit count. A fresh
32-bit masked count still has range 0–255 and the quotient 0–85 in the first
logged states. The loop-entry test constrains the masked count to at least three,
while the countdown uses the separately computed quotient. Its first decrement
retains -1–84; the trace later has `R8=-92` before a pointer at map byte 6,422
tries to read `+2` and rejects.

These states support lost upper-bound and nonzero quotient relations in this
compiler/verifier pair. Valid source inputs at most 36 permit at most twelve
groups and command reads through index 35. This diagnoses the observed abstract
path, not every path or one universal verifier cause. The division instruction
itself is supported; emission did not fail.

## Options and trade-offs

Three-visit grouping grows the entry from 153 to 257 BPF slots, compiler frame
16 to 32 bytes, static stack loads/stores 2/2 to 8/5, and direct call sites 24
to 40. Five dispatch sites account for two remainder visits plus three grouped
visits. No triple JIT exists because admission fails. A four-visit control is a
next small question: power-of-two quotient/remainder operations may preserve
different facts, but that remains unmeasured.

Retaining paired source code preserves its measured 34/35 admissions but
leaves the bound-36 work failure. Three-visit grouping preserves ordered source
visits with fewer iterations at the cost of quotient/remainder arithmetic,
more dispatch sites and spills; the rejected entries provide no runtime cost
measurement. A source-proven alternative count representation could require
more compiler analysis and new controls; this record establishes no such fix.
Dropping valid visits or changing verifier reasoning/budgets cannot preserve
the intended Linux and stock-admission obligations in [design P2/P4](../../docs/design.md).

## Decision and rule location

Keep this as a prototype fact. [Design](../../docs/design.md) owns faithful compiler
lowerings and the current verifier rules; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns real
execution evidence. Do not infer admission or performance from fewer source
iterations, smaller processed counters after rejection, or matching native checks.

## Notice it early

Read the first guard, mask, quotient and loop-entry states together with the
actual rejection. Follow which emitted value carries each bound. Keep rejected
programs outside BPF execution and JIT measurements.

## Related lessons

[Paired bound-36 work limit](px2-paired-loops-hit-work-limit-at-36.md),
[four-visit work exhaustion](px2-four-visit-groups-retain-bounds-but-exhaust-work.md),
[source counter width](px2-loop-counter-width.md).
