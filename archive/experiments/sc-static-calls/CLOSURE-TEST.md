# Static-call closure test

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../../../experiments/wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

**Both target selections pass stock KVM admission; 1,024 native/eBPF cases
match, with zero differences.** This is a synthetic compiler fixture, adding
zero configured-image source admissions. The static-call measurement remains
73/21,462 for its frozen M2 admission snapshot.

The closure test was rebuilt and rerun after discovery began following typed
source field initializers and stores. Compiler controls also retain constants
from an optimized field-writing helper, distinguish another field with the
same function prototype and another explicit object, and refuse selection
from mutable field candidates. These field controls are host compiler tests;
the KVM execution below still uses the small two-target closure.

The source fixture defines a key initially bound to `target_add`, a source
update selecting `target_add` or `target_xor`, and `caller`, which calls the
static-call declaration and multiplies its result by three. Both targets have
the binding's BTF/LLVM prototype, `long (long)`. A second fixture key with a
parameter-supplied target tests refusal of incomplete target sets on the host;
it is outside the executed closure.

The C++ lowering produces the binding registry and a typed entry. The C++
selection pass selects each permitted target in turn, changing the registry's
selected target and direct call. Product `whole_kernel/split --closure`
retains both target bodies, including after selection; LLVM extraction then
removes unrelated fixture functions/data and compiler registry metadata from
that unit. No missing body is supplied by extraction. An eBPF driver calls
`caller` and both targets, ensuring every permitted target belongs to the same
admitted program. No native source implementation, native call import,
trampoline body, text patch or rewritten BPF object is used by that program.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: `results/sc-static-fields-kvm-20261007`, `results/sc-static-fields-kvm-20261007/`, `results/sc-static-fields-20261007/controls/`.

[Full technical record and rounds](../../history/2026-10-10-sc-static-calls-rounds.md#closure-test).
