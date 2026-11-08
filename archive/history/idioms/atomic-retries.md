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

The [qualified-source repair](../../archive/experiments/u-imports/qualified-retries-20261017/analysis.md)
checks annotations on every matching variable, pointer, typedef, record and
member, and rejects explicit debug address spaces. A first ordinary alias
cannot hide a later qualified view. The scalar writable ABI keeps the same
address-space restriction. Eleven previously transformed counterexamples now
retain their complete source retry graphs; all 34 existing controls retain
their result. These source checks grant no field hint or reader capability.

[ACPI release control and CSVs](../../archive/experiments/u-imports/atomic-bitwise-20261011.md):
24→5 body instructions, independent global admission on stock and L1, and
4,096 sequential / 32 four-CPU separate-native comparisons with zero differences.
The stock literal-NULL call counterexample never executed; L1 rejects it.
[Earlier OR control](../../archive/experiments/u-imports/atomic-retry-20261011.md)
retains its original two-function evidence. WK measures the whole-image gain.

An LLVM byte or halfword atomic AND/OR/XOR with an unused old value also
lowers to the existing exact-width LOCK instruction when it has system scope
and sequentially consistent ordering. The descriptor retains the original
pointer, checks the one- or two-byte read/write span and writer authority,
and uses the source mask through its scalar ABI. No containing word is
touched. Volatile effects remain indivisible and observable. Observed old
values, weaker ordering, other scopes/address spaces and missing matching
descriptors retain their original LLVM operations. This rule establishes no
pointer origin, nullability, lifetime or incoming object size.
[Source-atomic controls and separate-native differential](../../archive/experiments/u-imports/narrow-atomic-bits-20261012.md).
