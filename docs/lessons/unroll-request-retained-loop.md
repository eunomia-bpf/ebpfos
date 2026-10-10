# An unroll request left an admitted bounded inspection loop

The [kernel copy-prefix prototype](../../experiments/proto/nofault-copy-prefix/README.md)
compiled three Clang 18 BPF v3 callers, each with `#pragma unroll` on a
32-byte destination inspection loop. Each compilation warned `loop not
unrolled`. The emitted programs retained a bounded inspection loop, and
the stock verifier admitted all three without changes to its analyses or
limits. Each program had 142 BPF instructions and 627 JIT bytes, including
reporting work, and delivered 1,600 measured copies in KVM.

A source unroll request does not describe the final control-flow graph.
Inspect actual compiler output and the admission log before making a code
shape or cost claim. Here the warning required an honest description of the
remaining loop; it did not invalidate the measured copy or require a repair.

Raw: `results/px3-nofault-copy-prefix-20261010-01/`; compressed build and
verifier logs retain the warnings and accepted instructions. The README
analyzes the run, and its CSV records admission, sizes and delivered calls.
