# Immutable integer tables

`constant_table_loads.cpp` selects initialized scalar values from immutable
LLVM arrays. For narrow power-of-two integer widths it packs several logical
cells into each 64-bit constant, selects the word and shifts out the cell.
The existing limit remains 32 selectable words per load; pointer tables retain
32 entries. The masked lane keeps every shift below 64, independently of byte order.

Each valid source element returns its exact integer value. GEP index arithmetic
is normalized modulo the pointer/index width, including wrapped valid addresses.
Out-of-object loads are undefined; their replacement adds no valid source behavior
requirement. Source allocation, not a cast's array spelling, determines the table.
Volatile/atomic reads, mutable or interposable storage, undefined initializers,
unsupported storage widths and mismatched GEP/load types remain unchanged.
This grants no pointer or write contract. WK measures admissions; the
[type-rule table](../../experiments/v-verifier/WHOLE-IMAGE.md) records focused checks and differential execution.
