# Immutable table bounds lost through quotient arithmetic

WK `212020` rejected both decimal helpers at `decpair` loads: verifier scalar
bounds did not retain the quotient/remainder relation. A 100-cell `u16` table
also exceeded the compiler's former 32-entry folding limit.
Packing logical cells into 64-bit constants keeps 32 selectable words, without
new memory contracts; source values and modular addresses remain unchanged.
Evidence: `results/v-packed-tables-20261010.tar.gz`; rule and limits:
[immutable integer tables](../idioms/constant-tables.md). Full WK gain is pending.
