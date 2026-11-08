# Derived addresses lost the callable-storage effect

Marking an object as carrying an unresolved function address is insufficient if derived pointers later regain a data-only classification. That would conceal callable storage from source-effect and target-set analysis.

## What happened

On 2026-10-10 [c981adb4](https://github.com/eunomia-bpf/ebpfos/commit/c981adb4) recorded an indexed-storage control: an unaligned code-address store marked the whole native object, but a variable record GEP reported `data=true` and `complete_domain=true`. The repair retains the mark through GEP/PHI/select/freeze origins; both results become false, while native pointer identity and unmarked data spans stay unchanged. See [the function-pointer idiom](../history/idioms/function-pointer-calls.md) and `results/sc-indexed-code-erasure-20261010.tar.gz`.

The C++ source-effect control is compiler evidence. It ran no KVM program and claims no whole-image admission gain. The lessons review did not rerun it.

The later numeric representation failure and its initially masked control are separate lessons: [numeric code-storage origin](numeric-code-storage-origin.md) and [declaration dominance](dominance-self-use-control.md).

## Root cause

The derived-pointer path trusted a native record stride/type without retaining the originating object’s unresolved code-transport effect. Integer representation changes were another path around the origin mark.

## Options and trade-offs

Trusting the derived data type is simple but loses a real effect and may falsely close a callback domain. Retaining the object mark across supported origin operations costs analysis work and can conservatively block otherwise representable data writes. Separating proven data-only spans preserves useful precision without inventing a target set. This fits P2/P3/P5: stock verification still needs complete typed targets, and unchanged pointer identity preserves Linux storage semantics. No runtime cost or admission gain is measured by this host control.

## Decision and rule location

[The function-pointer idiom](../history/idioms/function-pointer-calls.md) owns effect propagation and closed target sets; [design Components](../../docs/design.md) requires verified dispatch. No per-function exception or runtime fallback is introduced.

## Notice it early

Store a code address through an unaligned view, derive a variable-stride record pointer, and check that both data-only and complete-domain classifications remain false.

## Related lessons

[array member bounds versus allocation](array-member-bounds-versus-allocation.md), [indirect callx](indirect-callx.md), [source census authority](source-census-authority.md), [pointer roundtrip origin](pointer-roundtrip-origin.md).

## Erased fields still need producers, 2026-10-14

The [tracepoint group check/CSV](../archive/experiments/sc-static-calls/ERASED-PRODUCERS-20261014.md)
finds that marking `tracepoint_func.func` as code storage did not put its
stores and copies in the field graph. All 310 iterators lacked that residence.
The first candidate also dropped 226 ordinary-flow callbacks at each iterator;
the corrected graph unions both positive flows and preserves missing prototypes,
unknown writers and unread-body obligations. Exact same-field copies carry
values without granting a callable type. Raw failures, paired source queries
and compiler controls: `results/sc-erased-producers-20261014/`.
