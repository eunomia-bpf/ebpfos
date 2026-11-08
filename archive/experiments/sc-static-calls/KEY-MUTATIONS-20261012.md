# Static-key mutation accounting

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Index whole-cell stores/atomics and bounded clears/immutable copies; retain partial, crossing and unknown mutations | 0; WK pending | 20 host controls: seven target omissions corrected, thirteen false complete sets removed; existing static-call suite passes. No KVM/execution differential |

The old scanner saw only ordinary stores at offset zero. It missed atomic
exchange/compare-exchange and byte transfers, and ignored writes inside the
function cell. The new source effects retain conditional atomic targets and
NULL producers without changing any source instruction or ordering. Unknown
key identity/extent stays open; actual caller offsets precede disjointness.

Both plugins use the same 196 committed headers, verified against
`e674401a8818`. Four saved WK `115821` source units (`apic_setup_apic_calls`,
`apic_install_driver`, `restore_override_callbacks`, `__static_call_update`)
produce identical discovery bitcode before/after. They contain no binding
keys after extraction: this checks body preservation, not APIC target closure.
APIC's authority-coverage, unassociated updates and runtime dispatch remain
open; WK alone measures whole-image admission and closure.

[Key CSV](key-mutations-20261012.csv), 27 rows. Compressed raw commands,
outputs, exact compiler sources/headers and controls are retained under
`results/sc-key-mutations-20261012/`. The first BTF descriptor build stops
on variable memset; its final descriptor keeps the same types/prototype and
uses an empty diagnostic body. Original variable-write IR remains unchanged.
No canonical IR/BTF/image was copied and no full image batch ran.
