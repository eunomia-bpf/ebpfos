# Derived addresses lost the callable-storage effect

Marking an object as carrying an unresolved function address is insufficient if derived pointers later regain a data-only classification. That would conceal callable storage from source-effect and target-set analysis.

## What happened

On 2026-10-10 [c981adb4](https://github.com/eunomia-bpf/ebpfos/commit/c981adb4) recorded an indexed-storage control: an unaligned code-address store marked the whole native object, but a variable record GEP reported `data=true` and `complete_domain=true`. The repair retains the mark through GEP/PHI/select/freeze origins; both results become false, while native pointer identity and unmarked data spans stay unchanged. See [the function-pointer idiom](../idioms/function-pointer-calls.md) and `results/sc-indexed-code-erasure-20261010.tar.gz`.

The C++ source-effect control is compiler evidence. It ran no KVM program and claims no whole-image admission gain. The lessons review did not rerun it.

A later SC control reproduced the same omission through integer address
arithmetic and narrowing casts. A retained native declaration classified the
decoded address as data with an empty callback domain even though its source
allocation carried an unaligned code-address store. The repair retains the
refusal through numeric SSA operations, without recovering pointer identity.
Evidence: `results/sc-integer-address-erasure-20261010.tar.gz`,
`baseline-control.json`, `final-control.json`, `checks.json` and frozen sources.
The initial control also placed its declaration at the checked store: LLVM's
value-dominance API makes a definition unavailable inside itself. Moving the
declaration before the use exposed the actual omission. The LLVM 18 API
comment is retained as `dominators-excerpt.txt`; the product dominance test
was unchanged.

## Root cause

The derived-pointer path trusted a native record stride/type without retaining the originating object’s unresolved code-transport effect. Integer representation changes were another path around the origin mark.

## Options and trade-offs

Trusting the derived data type is simple but loses a real effect and may falsely close a callback domain. Retaining the object mark across supported origin operations costs analysis work and can conservatively block otherwise representable data writes. Separating proven data-only spans preserves useful precision without inventing a target set. This fits P2/P3/P5: stock verification still needs complete typed targets, and unchanged pointer identity preserves Linux storage semantics. No runtime cost or admission gain is measured by this host control.

## Decision and rule location

[The function-pointer idiom](../idioms/function-pointer-calls.md) owns effect propagation and closed target sets; [design Components](../design.md) requires verified dispatch. No per-function exception or runtime fallback is introduced.

## Notice it early

Store a code address through an unaligned view, derive a variable-stride record pointer, and check that both data-only and complete-domain classifications remain false.

## Related lessons

[array member bounds versus allocation](array-member-bounds-versus-allocation.md), [indirect callx](indirect-callx.md), [source census authority](source-census-authority.md), [pointer roundtrip origin](pointer-roundtrip-origin.md).
