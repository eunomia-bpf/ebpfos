# NEG and NOT/ADD agree on the integer but complement two carry flags

The [native negation control](../../experiments/proto/negation-complement-carry/README.md)
runs 128 comparisons at 8/16/32/64 bits on four-vCPU KVM, including 64
hard timer interrupts. It compares NEG with NOT followed by ADD 1 and
passes each operation's carry directly to an actual ADC on a distinct
full-width receiver. All measured integer results agree, but all 128
receiver results differ by one.

NEG computes a subtraction from zero. Its CF is set exactly when the
low-width input is nonzero; complement/addition produces the opposite
carry. AF also differs in every measured pair: NEG reports a low-nibble
borrow when that nibble is nonzero; the expansion reports an addition
carry when the original nibble is zero. Captured arithmetic flags XOR to
`0x11`, while OF, SF, ZF and PF agree. Neither difference depends on the
initial flag seed. Zero inputs and the signed minimum are included.
The observed CF rule agrees with Intel's [NEG reference](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2b-manual.pdf#page=163).

A compiler recognizing this integer identity must also account for live
machine flags. Replacing NEG with complement/addition requires explicit
subtraction flags or a finding that the relevant flags are unused. Checking
the final integer or signed overflow alone misses the carry consumer.
At 32 bits both sequences clear upper register bits; at 8/16 bits both
retain them. Those correct register writes do not repair the flag mismatch.

Evidence: `results/px3-negation-complement-carry-20261010-02/`, analyzed in
the prototype README with an [adjacent CSV](../../experiments/proto/negation-complement-carry/measurements.csv).
Independent arithmetic checks all values, six flags and receiver outputs;
all context and timeout checks pass. The same analysis and CSV retain the
initial failed host build in `results/px3-negation-complement-carry-20261010-01/`
and the subsequent CSV extraction error. Neither is represented as a
successful execution. The CSV was rebuilt from the original guest archive without
another execution after correcting its schema.

This is a native machine-operation control. BPF admission, a compiled
replacement, memory operands and LOCK forms were not tested. Reported
nanosecond timings include flag instrumentation and ADC, not instruction
cycles. No product code or canonical image was changed.
