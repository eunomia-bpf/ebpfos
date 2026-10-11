# Atomic bitwise retries

A volatile, aligned 32-bit system-scope strong CAS retry with sequentially
consistent ordering implements one atomic OR, AND or XOR when every attempt
uses the same object and constant operand, and a failed attempt supplies the
next expected value. Recover that operation and its winning old word. Keep
the initial volatile read, entry barriers, source field metadata and every
observable effect outside the retry. Additional retry loads, stores, calls,
fences, nonempty assembly or escaping success/aggregate values prevent recovery.
No iteration count or termination assumption is introduced.

The ordinary-memory domain requires the source `atomic_t` object and its
matching physical layout, or a complete unqualified four-byte scalar formal
under the existing writable-object ABI. Unknown source types, MMIO qualifiers,
address spaces and escaping views refuse. The ABI requires each caller to
supply the complete writable, non-null object; it grants no pointer origin,
field permission or lifetime. L1 checks literal NULL as well as nullable
pointer states at a non-null global argument. There is no function-name rule
or new safety annotation.

[ACPI release control and CSVs](../../experiments/u-imports/atomic-bitwise-20261011.md):
24→5 body instructions, independent global admission on stock and L1, and
4,096 sequential / 32 four-CPU separate-native comparisons with zero differences.
The stock literal-NULL call counterexample never executed; L1 rejects it.
[Earlier OR control](../../experiments/u-imports/atomic-retry-20261011.md)
retains its original two-function evidence. WK measures the whole-image gain.
