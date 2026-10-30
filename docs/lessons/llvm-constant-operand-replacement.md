# Replacing LLVM constant operands

LLVM shares constant values internally. Changing a constant operand with `Use::set` can corrupt that shared state. Use `Value::replaceUsesWithIf` when changing address operands while preserving direct calls; LLVM rebuilds the affected constants.

SECTION hit allocator failures while packaging native function addresses held in constant tables. The fixed shared symbol-address path passes the constant-table regression and the complete changed-source packaging step. Real KVM export and linked native comparison also pass. Raw diagnostics and controls are under `results/section/native-function-address-*`; the experiment record is [SECTION results](../../experiments/aot/section/results.csv).
