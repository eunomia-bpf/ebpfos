# Metadata-only bitcode writing changed generated instructions

The [scope experiment and CSV](../experiments/compiler/p-verifier-scope-20261026/analysis.md)
re-emitted 1,798 compiled units after adding D metadata. With ordinary bitcode
writing, 51 objects differed from the archived compiler's objects: 46 only in
BTF, but five also in instruction sections. Rebuilding each of those five
original inputs with the exact archived code generator reproduced its original
object. LLVM instruction equality alone was insufficient to establish equal
backend inputs.

`WriteBitcodeToFile(..., true)` preserves LLVM use-list order. After that change,
all 16,540 original compiled units retained identical instruction sections;
16,537 complete objects matched, with three BTF-only differences remaining.
The original five differing objects, transformed bitcode, commands and counts
remain under `results/p-verifier-scope-20261026/D-initial/`. This is compiler
evidence, not a new verifier verdict or a proof that the three BTF variants
will load. [Compiled-object CSV](../experiments/compiler/p-verifier-scope-20261026/step2-codegen.csv).

Use-list order affects later compiler choices even when a pass changes only
descriptive metadata. Preserving it avoids that observed source of unrelated
code changes; comparing actual emitted objects still exposes remaining BTF
changes. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns evidence and whole-image acceptance;
this lesson adds no new repository rule.

The [October26 E writer continuation/CSVs](../archive/experiments/u-imports/loop-order-20261026/analysis.md) checks the serialized source image as well as the in-memory edit. The preceding E artifact and the explicitly preserving writer both retain all 20,965 detailed LLVM hashes and ordinary SSA use orders, including both frozen lists; no regression is attributed to that cohort. A noncanonical-order fixture does lose its explicit ordering through the old writer while keeping its structural hash, and the preserving writer retains it. Five complete regenerated E objects match the previously KVM-tested objects. These are source/object diagnostics without a new verifier run, whole-image object comparison or admission gain. The old artifact, fixture and raw before/after records remain under `results/u-loop-order-20261026/`.

The [October26 U wave06 replay/CSVs](../archive/experiments/u-imports/wave06-loops-20261026/analysis.md) shows the limit of the local-use diagnostic: plain and E image preparation preserve all 21,594 detailed function hashes and ordinary intra-function SSA use orders, yet the two tagged hash walks generate different instructions and reject scalar-pointer accesses on both images. The cause is not isolated here. All ten untagged control ELF objects reproduce saved WK, and the three admitted binding-wait candidates preserve their instructions and permissions. Compare the actual objects; equal local hashes/use orders do not establish identical target instructions or equivalence. No source rewriting, verifier budget change or default integration is used.

The [wave07 continuation/CSVs](../archive/experiments/u-imports/wave07-20261026/analysis.md)
identifies a compiler analysis barrier for that class. Both hash-walk plain
units recompile to their saved ELF bytes, and the tagged lowered bitcode
reproduces the prior inputs. The address-result predicate rejects every
function annotation, so E's function-only loop tag disables the predicate for
180 pointer-returning source functions. An annotation-free diagnostic scope
restores all 180 results, including both hash walks and the newly measured
find_uprobe_rcu. Actual tagged inputs lose the ordinary read profile and
reader calls, then fail scalar-pointer checks before using E. All 20,965
source names are scanned; both frozen lists have zero predicate changes.
The diagnostic emits no candidate and proves no admission gain. Preserved
instruction hashes and use order cannot detect a metadata-dependent compiler
analysis decision; the generic annotation distinction remains to be repaired
and measured over the affected class.

The [result-contract repair/CSVs](../archive/experiments/u-imports/loop-results-20261026/analysis.md)
distinguishes that function-only loop tag from result annotations instead of
deleting tags. Paired compilation of all 180 source matches retains 138 objects
on each side, with no compiler loss. The candidate restores all 138 original
WK instruction streams; fourteen compiled frozen direct callers also match
WK. The finite KVM pair gains 22 own admissions/nineteen complete loads,
including five newly admitted loop failures and seventeen recovered earlier
own admissions. A sixth loop reaches an unchanged pointer refusal after E.
Full frozen admissions remain unestablished: their caller loads stop at
imports, and a saved WK ELF for one missing old admission refuses the same
instruction check as both tagged variants on this image. Equal instruction
bytes do not alone establish equal admission across load contexts. No
whole-image gain, default E integration or execution equivalence is claimed.
