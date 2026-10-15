# Typed pointer records at the native boundary

| Rule | Advanced / admitted / lost | Differential test |
|---|---|---|
| Preserve complete typed pointer fields in physical C registers; emit the body directly | Native exports **0→3/4**; scoped imports **1 / pending WK /0** | One KVM family: **32,768** complete return/store pairs, including aliases; **0 differences**. Seven family controls and41 prior exporter controls pass. |

The complete registered pointer-record class adds `copy_strings`, `count` and
`do_execveat_common`; `release_pages` retains its multi-alternative-union refusal.
Padding, overlapping/incomplete fields, ambiguous contracts, address-space
changes and pointer-record returns still refuse. Pointer leaves retain their
original BTF graphs; no address becomes an integer. The three actual entries
contain body instructions with **zero adapter jumps**. All four original
bodies pass LLVM diff; original globals and callers remain intact.

KVM registers **5,898** native entries; all **5,895** prior prototype graphs and
function tags are unchanged. Seven dispatch controls pass; the original
per-CPU section remains159,040B. All281 ordinary initcalls retain source order;
two console initcalls use Linux's separate section. Clang/LLD18.1.3,
pahole1.31, L1 source `e96d53bd85913f540a76d132d39646061aa1befd`.

The actual `__x64_sys_execve` raw canonical extraction advances past its old
`do_execveat_common` import refusal; `do_execveat_common` itself retains the
same earlier `_printk` stop. These two scoped host comparisons are not WK
prepared inputs, full compilation, verifier admission or in-place activation.
The earlier13-root diagnostic remains separate; no new scheduler admission.

Three fresh KVM loads of the ordinary direct-call diagnostic each have one
`E8` to original `nop_func`, zero adapter/indirect calls. At4,096 calls, paired
medians are **1.206 /1.206 /0.908 ns per call**;930 timed result checks match.
These include loop/register/placement effects, not isolated instruction
latency or timing of the three pointer-record bodies.

WK handoff: `.build/p-native-binding-bulk-20261014/pointer-records/image-direct`
and [compiler definition](native-pointer-record-20261015.def); recapture image
IDs. No separate full-image/module eBPF batch or verifier change.
[Class](pointer-record-abi-20261015-class.csv), [checks](pointer-record-abi-20261015-checks.csv),
[imports](pointer-record-abi-20261015-imports.csv), [inputs](pointer-record-abi-20261015-inputs.csv),
[timing](pointer-record-abi-20261015-boundary.csv), [samples](pointer-record-abi-20261015-boundary-samples.csv),
[pairs](pointer-record-abi-20261015-boundary-pairs.csv), [calls](pointer-record-abi-20261015-boundary-code.csv),
[earlier diagnostics](pointer-record-abi-20261015-diagnostics.csv).
Raw: `results/p-native-coherent-20261015/abi-frontier/` (eligible for retirement
after this analysis and CSVs are pushed; old citations are historical).

Operator-requested retirement removed **4,041,428,992 allocated bytes** from766
published P raw/build paths. [Receipt](pointer-record-abi-20261015-retirement.csv).
Only active ABI diagnostics and consumed WK/RT image/compiler inputs remained.

After publication, retired a further **1,037,914,112 allocated bytes**
from completed raw, two superseded image trees and final-link intermediates.
[Final retirement receipt](pointer-record-abi-20261015-final-retirement.csv).
The final handoff image and active WK/RT inputs remain; raw citations above
are now historical.
