# Four-visit remainder last admitted with more stack accesses

Moving the remainder after the full groups changed stock admission even though
compiler frames, static stack accesses and peak verifier states grew.

## What happened

On 2026-10-10, [28971933](https://github.com/eunomia-bpf/ebpfos/commit/28971933e2bf9c5006bf768f0f9c2b8c0021e3e4)
published this measured source-shape comparison.

The [remainder-placement prototype](../experiments/proto/archive/loops/bpf-loop-four-remainder-placement/README.md)
compares four-visit pointer countdown loops at bounds 34/35/36. Only remainder
placement differs between same-bound builds: up to three visits before or after
full groups. Both retain visits and volatile effects in order, captured 64-bit
count, command inputs and `-fno-strict-overflow` on BPF and separate native builds.
Clang 18.1.3/LLVM 18 compiles BPF v3; one real KVM guest runs stock Linux 7.1.8
#10 verifier/JIT/budgets unchanged.

First placement reproduces all three work-limit failures at 1,000,001 processed
instructions against limit 1,000,000. Last placement admits all three: 790,365
processed at 34/35, 918,727 at 36. Last-minus-first differences are -209,636/
-209,636/-81,274 against budget-stopped prefixes, not exact savings against
unmeasured complete verification. Peak states increase 248/248/273; last bound
36 explores 34,150 total states versus the rejected prefix's 29,088.

All 1,728 admitted BPF checks and 3,456 separate native checks match an independent
oracle. Admitted entries cover all valid counts and remainder classes, including
BPF count 36. Rejected first-form BPF never executes; above-bound returns are
not executed. Final snapshots do not prove all intermediate writes, faults,
concurrency or Linux equivalence. No timing, re-entry cost or WK admission gain.
Raw: `results/proto-bpf-loop-four-remainder-placement-20261010/`; the report and
adjacent CSV retain key data, with compressed complete compiler/guest output.

## Root cause

The source control-flow change is sufficient for different admission in this
compiler/verifier pair. [Read-only code comparisons](../experiments/proto/archive/loops/bpf-loop-four-remainder-placement/loop-code.csv)
confirm identical first-form text/relocations and counters versus the preceding
run. The last form starts full groups at the initial cursor and carries the
remainder across the loop into final branches. It retains seven dispatch sites
and 56 direct call sites, while emitted entry slots fall from 338 to 330 and
conditional branches from 63 to 62.

Compiler frames grow 32 to 40 bytes; static stack loads/stores grow 7/5 to 15/7.
Admission therefore cannot be predicted from spills or peak states alone.
Successful last logs retain only statistics; no detailed successful-state trace
or particular pruning mechanism is established. The result compares measured
admitted work with the first form's capped failure, never modified verifier limits.

## Options and trade-offs

Keeping remainder first preserves the earlier simple countdown shape but
rejects these bounds. Moving it last retains ordered source visits while
carrying remainder state across the loop; the measured price is a larger
frame and more static stack accesses. Both use ordinary compiler output and
unchanged stock verification, fitting [Design Compilation](../../docs/design.md).
A generic Linux transformation would additionally need a source argument
for every intermediate effect and exit; final fixture snapshots alone do
not provide it. Raising budgets or capping Linux work would violate that
design. [Measured comparison](../experiments/proto/archive/loops/bpf-loop-four-remainder-placement/README.md).

Native entry bytes fall 1,407 to 1,323. Admitted last entries load 922 BPF slots,
JIT 5,036 total/1,492 entry bytes; first entries have no loaded/JIT sizes because
admission fails. No CPU performance inference follows. Bounds 37/38/39 are a
next small question for this remainder-last shape; no bound is imposed on Linux.

## Decision and rule location

Keep this as a prototype fact. [Design](../../docs/design.md) owns faithful compilation
and the current verifier rules; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns real execution
evidence. [The preceding lesson](px2-four-visit-groups-retain-bounds-but-exhaust-work.md)
records the remainder-first failures. The bounded control is not a generic
compiler rule or WK fix.

## Notice it early

Measure the actual admission after changes to loop/remainder placement. Compare
work counters with their stopping causes alongside code and stack, and separate
successful statistics from detailed failure traces.

## Related lessons

[First-placement failures](px2-four-visit-groups-retain-bounds-but-exhaust-work.md),
[equal counters through 39](px2-four-visit-work-counters-stay-equal-through-39.md),
[the tenth group](px2-four-last-hits-work-limit-at-40.md).
