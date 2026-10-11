# Literal absent callbacks

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Partially evaluate a literal NULL callback in the actual helper body before ordinary inlining | Pending WK; `cpupri_find` loses its unresolved `cpupri_find_fitness` dependency | Twelve new compiler controls and both existing suites pass; KVM differential pending |

WK `020934` already compiled the caller, but libbpf stopped at the helper's
missing BTF before checking it. The helper blocks 10,589 overlapping compiled
closures; this change removes one caller edge, not that entire hub. Its frozen
source-flow ranking has **0 CORE / 10 image roots**. APIC read/write and clock
remain the larger priorities (10,601 / 10,600 / 10,597 compiled closures);
their unknown updates and writers remain open. No published admission loss
names SC as owner.

The C++ pass preserves the exact IR ABI in a temporary copy. Source constant
guards must make every indirect call unreachable. Remaining assembly needs a
complete LLVM MC memory summary without writes; source field-write contracts,
open callbacks and incomplete decoding retain the original dependency. Ordinary
LLVM inlining removes the temporary copy without creating a callable prototype.
The public helper's instructions and operands remain unchanged, including its
unresolved callback.

Only these two bodies were materialized from canonical LLVM 18.1.3 IR. The
same pair was extracted from WK `052645Z` preparation with WK's unchanged
selected-function tool. Final product lowering passes LLVM verification;
WK's saved lowering recipe emits **118 BPF instructions / 944 bytes / 0 CALLX**
for the caller. Admission, closure-complete movement and source execution are
unmeasured. WK alone runs the image.

[Key CSV](absent-callbacks-20261011.csv). Raw
`results/sc-absent-callbacks-20261011/`, compressed after publication as
`results/sc-absent-callbacks-20261011.tar.gz`: frozen compiler, selected units,
queries, exact recipe, final outputs and initial failed controls. LLVM cleanup
initially erased an unguarded NULL call as undefined behavior; the repaired
reachability check refuses it. Initial control-build and instruction-count
diagnostic failures are retained. Canonical IR/BTF/images are referenced in place.
