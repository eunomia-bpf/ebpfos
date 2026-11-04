# Shallow pointer-field caller bindings on the BusyBox set

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

The matching 993-function BusyBox set now emits **221 BPF objects** and
admits **63 functions with the stock verifier**. The isolated caller-binding
change is **+0 compiled / +4 admitted** against the same-IR control
(221 compiled, 59 admitted). No compiled or admitted function is lost.
These are synthetic-entry admissions, not compiled functions substituted
into the live BusyBox path. Runtime `D_L` is unchanged.

| Same-IR arm | BPF compiled / 993 | Stock admitted / 993 |
| --- | ---: | ---: |
| Ordinary checked map roots | 221 | 59 |
| Shallow pointer-field stack roots | 221 | 63 |
| This rule | 0 | +4 |

The preceding S set's largest verifier failure class was invalid memory
access (69 functions). A pointer loaded from a diagnostic map is a scalar;
it cannot supply a typed child object. The entry-root pass now optionally
constructs a shallow caller stack object using the target's LLVM accesses.
It copies unknown scalar data from the ordinary map root and fills aligned
pointer fields with separately checked map-value pointers. The callee's
instructions, pointer loads and scalar-dependent branches remain unchanged.
The stock verifier follows the pointer spills and checks all actual accesses.
No function names select the rule; no kernel or verifier changes are involved.

Enable it with whole-kernel `--entry-pointer-fields`, or
`P_ROOT_POINTER_FIELDS=1` when invoking the root pass directly. It applies
to arguments already selected by the existing root rule. Dynamic or negative
root offsets, unaligned pointer fields, root memory intrinsics or assembly,
insufficient keys, and excessive object extents keep the map-root control.
Child pointers are one level deep; calls and deeper pointer fields are not
summarized. The stock verifier retains responsibility for the complete frame,
initialization, nested accesses, pointer escapes and loops.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: `results/u-busybox-cmpxchg8-20261003/trace/executed-functions.tsv`, `results/s-busybox-pointer-fields-20261003/`, `results/s-busybox-pointer-fields-20261003/paired-shared.py`.

[Full technical record and rounds](../../archive/history/2026-10-10-m2-busybox-set-rounds.md#pointer-field-roots).
