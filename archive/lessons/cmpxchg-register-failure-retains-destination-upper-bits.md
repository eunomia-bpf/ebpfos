# A failed 32-bit register CMPXCHG preserved its destination upper bits

Instruction pseudocode can describe a same-value assignment without establishing a physical narrow register write. Treating every CMPXCHG destination as written on mismatch would clear bits that the measured native register instruction preserves.

## What happened

On 2026-10-10 [7f873580f](https://github.com/eunomia-bpf/ebpfos/commit/7f873580f91791496c68aa651cab3cfc47959a83) published the control and its failed initial hypothesis.

The [register compare/exchange control](../../experiments/proto/archive/native-abi/cmpxchg-register-aliases/analysis.md)
on an AMD EPYC 7R12 KVM guest measured four operand-alias forms at
8/16/32/64 bits. Each of two complete module initializations executed 512
operations, including 256 hard timer interrupts. The original module
predicted an unconditional width-sized destination write; 72 failed
32-bit comparisons per invocation rejected that prediction. Original
expected values, failure counts, EINVAL and guest exit/error remain in
its adjacent CSV. This is a useful failed hypothesis, not a passing module.

Every failed 32-bit comparison cleared the accumulator's upper bits and
retained the complete separate destination register. Both low-width values
can agree with a same-value destination write while the upper bits distinguish
it. Conversely, a successful 32-bit comparison cleared destination upper
bits even when its source was the same register, while an accumulator that
was not the destination retained its original upper bits.

## Root cause

The [Intel reference's pseudocode](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2a-manual.pdf#page=283)
assigns the old destination back on failure. The original oracle treated that
same-value assignment as a physical width-sized register write. The measured
AMD register form does not support that inference. The
[read-only memory control](../../experiments/proto/archive/native-abi/cmpxchg-readonly-mismatch/analysis.md)
had already observed a failed comparison requiring write permission.
Register and memory effects therefore need separate treatment; neither
measurement establishes the other's write behavior.

Operand aliases also require the original register values. With the
accumulator as destination, the comparison always matches before the source
replaces it. Flags remain the original subtraction's flags: 384 measured
ZF-set cases have a nonzero final destination. Checking exchanged values
alone misses both the selected register write and the meaning of flags.
Independent analysis matches all 3,072 full-register observations and
1,024 six-flag results, and retains the 144 original-model failures.

Raw `results/px3-cmpxchg-register-aliases-20261010-01/` is analyzed in the
prototype README with an [adjacent CSV](../../experiments/proto/archive/native-abi/cmpxchg-register-aliases/measurements.csv).
Both initialization ordinals are retained; the known
[BusyBox failed-init retry](busybox-insmod-retries-failed-module-init.md)
explains their occurrence without treating them as duplicate records.
All CPU, IRQ, page-fault, before/after context and timeout checks pass.
Original source, module/disassembly, archive and audits remain compressed.

This is a native register control, with no LOCK prefix, memory atomicity,
BPF admission or compiled replacement. Intel execution and other processors
remain unmeasured. No product code or canonical image changed.

## Options and trade-offs

Unconditionally applying the ordinary 32-bit zero-extension rule is simple but contradicts these full-register observations. Conditional writes based on the original comparison and operand snapshots preserve the measured AMD behavior; they require alias-aware lowering and separate flag updates. Reusing the memory rule would confuse access permission with register state. Leaving unsupported processor/forms explicit costs coverage until their semantics are established. None of these choices raises stock-verifier budgets; any resulting C++ MC lowering still needs emission, admission and differential tests. Extra state selection may affect code size and speed, neither measured here. This fits [Design P1/P4 and compilation](../../docs/design.md): translate the actual source machine operation rather than its convenient arithmetic approximation.

## Decision and rule location

[Design P4 and assembly compilation](../../docs/design.md) own faithful operation effects; the [prototype](../../experiments/proto/archive/native-abi/cmpxchg-register-aliases/analysis.md) retains this conditional-register observation and rejected oracle. This control adds no product lowering or universal processor rule. Its original EINVAL verdict remains evidence, rather than being replaced by a claimed passing run.

## Notice it early

Seed nonzero upper halves, test success and mismatch, and vary accumulator/source/destination aliases. Capture original operands, complete output registers and live subtraction flags. Compare original expected values and actual outcomes together; matching low-width integers alone hides this failure.

## Related lessons

[Memory mismatch still needs write permission](compare-mismatch-still-needs-write-permission.md), [flags and atomicity](machine-flags-and-atomicity.md), [MULX input snapshots](mulx-input-snapshot-and-high-destination.md), [failed module-init retries](busybox-insmod-retries-failed-module-init.md).
