# Module comparison crashed while reduced function pairs matched

The [callback-import repair/CSV](../archive/experiments/sc-static-calls/NATIVE-INITIALIZER-REGRESSIONS-20261013.md)
records LLVM 18.1.3 `llvm-diff` exiting −11 on two selected-source modules.
Both modules verify. Extracting the three compared functions individually
with `llvm-extract` yields three successful comparisons without changing their
instructions. The crash's cause is unisolated; function equality does not
establish equality of the enclosing modules or a closed source dependency set.

Raw: `results/sc-native-initializer-regressions-20261013/`;
`module-diff-initial-attempt.json.gz`, `callback-body-diff.log.gz` and
`body-diff-commands.json.gz` retain the failure and bounded successful scope.


The [compiler request check/CSVs](../archive/experiments/sc-static-calls/SCHEDULER-REQUEST-PIPELINE-20261015.md)
encounters another comparison cost on a lazy whole-image module: individually
printing 159 functions repeatedly rebuilds module slot tracking. That diagnostic
was stopped before producing requests. The retained checker prints selected
instructions with one `ModuleSlotTracker` per snapshot and compares global
initializer identities separately. It checks the selected source class, not
byte equality of the enclosing image; the interrupted attempt and initial
API compile error remain diagnostics. No performance benchmark is claimed.

The [common native boundary audit/CSVs](../../experiments/p-asm-files/native-common-catalog-20261015.md)
finds a diagnostic recurrence: printed metadata slot numbers and attribute group
IDs differ after adding catalog/debug records even when original instructions
and metadata graphs do not. The retained analysis compares semantic attributes,
metadata graphs and metadata-valued operands in analysis copies, undoing only
recorded private symbol renames there. All22545 original functions and32622
allocations match before three later source-unit rebuilds. No loaded code is
rewritten for comparison, and the later image gets no byte-equality claim.
Initial false differences and corrected audit remain under
results/p-native-common-catalog-20261015/.

The [reference-provider comparison/CSVs](../archive/experiments/sc-static-calls/REFERENCE-PROVIDER-LAYOUT-20261016.md)
recurs when adding getter debug records renumbers printed metadata slots.
The corrected in-memory diagnostic compares instruction, opcode, operand and
subprogram identities:115 retained native bodies and124 canonical bodies stay
unchanged. Exporter decisions and generated definition text also match. The
initial false text comparison remains under `results/sc-reference-declarations-20261016/`.

The [NULL-ABI committed-source replay/CSV](../experiments/p-asm-files/native-null-formals-20261016/reproducibility.csv)
finds `llvm-diff` returning0 while reporting two declarations present only on
the left. A zero comparison status does not establish identical symbol sets.
Check definition presence independently:all243 definitions remain and214
native imports reproduce;only two unused declarations disappear. Executable
instructions match,but enclosing bitcode identity is not claimed. The exact
comparison and definition-set readback are retained in the cited raw run.

The [GP-variadic refresh/CSVs](../experiments/p-asm-files/native-variadic-direct-20261016/checks.csv)
repeats the LLVM18 broad-comparison crash(rc139) after reporting the expected
changed entries. Comparing the three original functions explicitly succeeds;
matched scoped machine code agrees too. The partial broad diagnostic stays
in compressed raw and supports no enclosing-module equality claim.


The October16 [fixed-callback bulk audit](../experiments/p-asm-files/native-callback-bulk-20261016/analysis.md) repeats the LLVM18 SIGSEGV while comparing ten selected originals in their native modules. An analysis-only clone maps every original global to its same-named retained identity before LLVM FunctionComparator: nine match; its conservative migration_cpu_stop nonmatch supplies no equality claim. Reducing that one original with llvm-extract lets llvm-diff return0 with empty output. These scoped checks establish instruction/attribute agreement, not enclosing bitcode identity. The initial helper build also shows LLVM ValueMap iteration returns a ValueTypeProxy temporary: iterate by value rather than auto&. Failed comparison/build receipts remain in the cited raw run and [diagnostics CSV](../experiments/p-asm-files/native-callback-bulk-20261016/diagnostics.csv).
