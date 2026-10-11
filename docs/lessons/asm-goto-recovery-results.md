# Asm-goto results can remain live on recovery successors

An exception label does not establish that an output is unused there.
Inspect the actual source IR, including stores and PHI incoming edges.

The [October 11 scoped check](../../experiments/p-asm-files/goto-results-20261011.md)
extracts WK's prepared `copy_from_kernel_nofault`. Its 16/32/64-bit recovery
blocks store the output-only asm register; the failed MOV preserves an
incoming value that the constraints do not bind. Dropping that result or
substituting the loaded value would change an observed store. Both compiler
versions retain this refusal. The byte recovery does not observe its output.

The shared C++ successor-use check now also serves the general MC emitter:
compiler-private return tuples omit results only where the caller cannot
observe them before the next execution of the source site. Instruction
effects, internal reads, stack identity and DF obligations remain checked.
The paired KVM representative matches 1,024 ordinary branch cases and gains
stock admission; it neither provokes faults nor repairs the core function.
See the report's CSVs and `results/p-goto-results-20261011.tar.gz` for source
IR, refusal logs and separate guest observations. This is P1 caller binding;
unknown execution state remains a P7 obligation.

The [register-progress controls](../../experiments/p-asm-files/register-progress-20261011.md)
exposed another stale negative case: an exception record naming NOP does not
make that NOP fault or invalidate DF. The previous compiler fails the same
assertion. The control now uses a real MOV load; the inert NOP record is a
positive control. Both initial failures and the passing six-method retry are
retained in `results/p-register-progress-20261011.tar.gz`.
