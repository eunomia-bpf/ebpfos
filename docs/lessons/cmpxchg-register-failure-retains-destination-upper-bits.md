# A failed 32-bit register CMPXCHG preserved its destination upper bits

The [register compare/exchange control](../../experiments/proto/cmpxchg-register-aliases/README.md)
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

The [Intel reference's pseudocode](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2a-manual.pdf#page=283)
assigns the old destination back on failure. I incorrectly treated that
same-value assignment as a physical width-sized register write. The measured
AMD register form does not support that inference. The
[read-only memory control](../../experiments/proto/cmpxchg-readonly-mismatch/README.md)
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
prototype README with an [adjacent CSV](../../experiments/proto/cmpxchg-register-aliases/measurements.csv).
Both initialization ordinals are retained; the known
[BusyBox failed-init retry](busybox-insmod-retries-failed-module-init.md)
explains their occurrence without treating them as duplicate records.
All CPU, IRQ, page-fault, before/after context and timeout checks pass.
Original source, module/disassembly, archive and audits remain compressed.

This is a native register control, with no LOCK prefix, memory atomicity,
BPF admission or compiled replacement. Intel execution and other processors
remain unmeasured. No product code or canonical image changed.
