# Checked multiplication acquired a wide libcall after IR lowering

Inlining the bound `tnum_mul` call removed the first aggregate-return failure
in `adjust_scalar_min_max_vals`, but LLVM 18 BPF still synthesized four
unsupported `__multi3` calls from `llvm.smul.with.overflow.i64` during code
generation. An earlier pass scanning explicit wide IR operations could not
see arithmetic introduced later by the backend. The native two-result
intrinsic itself therefore needed lowering, independently of function calls.

The late ABI pass now keeps both scalar results explicit for integer widths
1–64. Narrow products fit exactly in a 64-bit intermediate; larger products
use 32-bit limbs for their high word. Signed magnitudes and their limits use
modular arithmetic, including the signed minimum. Each input is frozen once
before repeated uses; native targets, vectors, wider types and other
intrinsics retain their existing behavior. This costs instructions rather
than changing verifier rules or inventing a callable result buffer.

Evidence: `results/v-overflow-results-20261010.tar.gz`,
`adjust-baseline-codegen.log`, `adjust-lower.log`, `adjust.o`,
`host/summary.json` and `differential-corner/`. Exact baseline/candidate ABI
plugins differ only by this lowering. The selected verifier body emits
1,701 slots; its execution/admission remain for WK. The host comparison uses
the unchanged LLVM intrinsics as oracle, including exhaustive byte inputs.
The KVM control uses separate native/BPF boots and preserves earlier failed
attempts: a source-name check missed the encoded BTF name, and an optimized
switch formed table reads through pointer selects that the existing
constant-table pass does not fold. That address-bound failure remains open;
the final multiplication control constructs its signed-minimum corner with
one scalar branch, while the unchanged multiplication exports stay global.

Implementation: `tools/componentizer/component_link/overflow_results.h`,
called by `abi_debug_pass.cpp`; outcomes are in the short
[type-rule table](../../experiments/v-verifier/WHOLE-IMAGE.md).
