# NEG and NOT/ADD agree on the integer but complement two carry flags

An integer identity can lose live machine flags and change the next compiled
instruction's observable result. The 2026-10-10 native NEG control compares
the complete register, defined flags and a following carry consumer, finding
equal negated values but different ADC results.
[Published experiment](https://github.com/eunomia-bpf/ebpfos/commit/3e9f224afc031ba448097f30a4526be6cb1a06f9).

## What happened

The [native negation control](../../experiments/proto/archive/native-abi/negation-complement-carry/analysis.md)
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

## Root cause

NEG produces subtraction flags; NOT followed by ADD produces addition flags.
Equal modular integers do not imply equal borrow and carry state. The
[independent arithmetic audit](../../experiments/proto/archive/native-abi/negation-complement-carry/analysis.md)
derives the flags separately and retains every following receiver result.

A compiler recognizing this integer identity must also account for live
machine flags. Replacing NEG with complement/addition requires explicit
subtraction flags or a finding that the relevant flags are unused. Checking
the final integer or signed overflow alone misses the carry consumer.
At 32 bits both sequences clear upper register bits; at 8/16 bits both
retain them. Those correct register writes do not repair the flag mismatch.

Evidence: `results/px3-negation-complement-carry-20261010-02/`, analyzed in
the prototype README with an [adjacent CSV](../../experiments/proto/archive/native-abi/negation-complement-carry/measurements.csv).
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

## Options and trade-offs

- Preserve NEG as a single-instruction KOperation with its complete proof
  semantics: follows the [design](../../docs/design.md) where an opcode needs a machine
  operation, but requires that opcode's proof and JIT implementation. This
  fixture tests neither, and supplies no admission result.
- Lower its result and defined flags explicitly: can preserve Linux behavior
  through ordinary verified scalar arithmetic, but requires width-specific
  subtraction carry/auxiliary carry and partial-register writes. More
  operations may cost code and verifier work; neither cost is measured here.
- Use complement/addition only after establishing that the differing flags
  are dead: potentially simpler code, with the extra effort of sound flag-use
  analysis. The measured ADC consumer makes that premise false here. A stock
  verifier accepting the sequence would not establish machine-semantic
  equivalence. Raising budgets or dropping a live flag is not a repair.

## Decision and rule location

The [design's compilation and P4 requirements](../../docs/design.md) own faithful
instruction lifting. This control constrains a future lowering; it publishes
no product rewrite. The [prototype](../../experiments/proto/archive/native-abi/negation-complement-carry/analysis.md)
and adjacent CSV retain successful execution, failed build and failed
extraction separately.

## Notice it early

Include zero, the signed minimum, low-nibble boundaries and a real live ADC
consumer. Check complete register writes and each defined flag, rather than
the negated integer alone. Retain partial-width upper bits and the 32-bit
zero extension. These checks come from the measured control and its audit;
they are bounded evidence, not a proof for memory or LOCK forms.

## Related lessons

- [INC/DEC preserve carry for the next instruction](inc-dec-preserved-carry-reaches-next-instruction.md).
- [Carry folding loses arithmetic flags](carry-folding-loses-arithmetic-flags.md).
- [Machine flags and atomicity](machine-flags-and-atomicity.md).
