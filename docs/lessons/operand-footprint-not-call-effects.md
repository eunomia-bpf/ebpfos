# An operand footprint was not a complete call effect

`describeKoperationMemory` describes one fixed-width operand, not every
addressable effect of a call. The fault-MOV producer in
[asm_function_lifter.h](../../tools/componentizer/plan/asm_function_lifter.h)
passes both the memory address and a separate four-byte status destination,
but annotates only argument 1. The status is initialized and read separately.
Ignoring it in a whole-call summary would omit an actual output; this is a
source-review inference, not an observed unsafe admission or execution.

The SC candidate tried an explicit complete-footprint mark, excluding calls
with additional pointer operands. It was withdrawn without a plugin build
or run because current WK applicability/gain was not established. Ten C++
BTF lookups and the existing preparation log are the only measured evidence.
[Short analysis, CSV and retained patch](../../experiments/sc-static-calls/operation-effects.md).

[Design source write authority](../design.md) and the
[function-pointer idiom](../idioms/function-pointer-calls.md) retain complete
effect obligations. Individual operand metadata supplies neither an absence
of other writes nor a closed target set. Related:
[unavailable callee effects](unavailable-callee-effects-keep-bindings-open.md).
