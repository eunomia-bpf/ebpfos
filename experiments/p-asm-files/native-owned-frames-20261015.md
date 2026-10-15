# Image-owned native call records

| Group | Size | Progress | Differential test |
|---|---:|---|---|
| ABI class PoC: value structs, two-register results, eight arguments, pointer fields | 4 functions | advanced 4, admitted 4, lost 0; PoC only | 16,384 real KVM BPF/native comparisons, 0 differences |
| 8250 outside boundary | 80 APIs | 60 generated; 14 retain semantic contracts on existing ABI; 6 variadic refusals; original callers not wired | No per-entry tests; WK module result pending |

Native acquire/release entries return each frame's exact image BTF type. Zeroed,
per-call storage preserves reference tracking; typed stores retain field authority,
pointee, NULL and lifetime checks. The bridge checks pointer fields before calling
the original. Allocation failure returns an error in the PoC. Five KVM safety
controls reject; 4,096 NULL-field calls return the checked error. A separate native
family matches 16,384 comparisons. No verifier, budget or KOperation change.

[Paired cases](native-owned-frames-20261015-cases.csv), [controls](native-owned-frames-20261015-controls.csv),
[all module entries/reasons](native-owned-frames-20261015-module.csv),
[counts/identities](native-owned-frames-20261015-counts.csv).
5,652 IDs register in ten successful groups; all 5,639 previous FUNC graphs and
26,124 allocated payloads remain (five append-only changes). The image is a **PoC**,
`.build/p-native-binding-bulk-20261014/owned-frames/image`; original module ABI
validation, generic caller wiring and extern-data binding remain. SC retains
indirect dispatch and may reuse these checked frame capabilities.

Compressed raw: `results/p-native-owned-frames-20261015/` (exact sources, binaries,
commands, native image link, three KVM guests and host controls).
`results/p-module-boundary-20261015/` retains the earlier registration-only relink:
40 additions selected from 80 APIs, no KVM; superseded by WK's already boot-checked
5,700-ID image. [Diagnostic extract](native-owned-frames-20261015-registration-diagnostic.csv).
The registrar now refuses a conflicting source mapping even for a new native
symbol: the 80-name definition changes from a strict parse failure to success
(39 additions, 40 existing, 1 already-bridged source kept). Bulk selector controls
cover 5,009 rows. This does not add a new module registration claim.
The first negative-control attempt used an older loader without field-table support;
its usage failures remain raw; the rebuilt loader supplies the four actual refusals.
