# G: original C statics after LLVM linkage promotion

## Question and repair

Can the original/native binder recover a C static after extraction promotes its LLVM linkage? The failing `acpi_ex_add_table` source has `_acpi_module_name.19054` as `weak_odr` while its original debug declaration remains `isLocal: true`, `_acpi_module_name`, source line 20. The old `bindNames` skipped the declaration before applying the existing source proof.

Remove that redundant LLVM-local gate in the shared binder. Every eligible global still passes `sourceKey` and `find`: original C-local declaration, source identity, name, scope and source-unit disambiguation. Conflicting declarations, competing claims and occupied symbols remain rejected. Original external C declarations gain no static identity. Native symbol references still use the ordinary link/load path; typed views retain their existing physical type, extent, allocation and access checks. No new initializer, private copy, byte-equality alias, function annotation, verifier relaxation or ordinary-path check is introduced.

The real original allocation is `_acpi_module_name.19065`, address `ffffffff81775dcb`, size 9 in the matched native ELF. The repaired output references this existing symbol through `.ksyms`; it does not create another table.

## Focused before/after result

| Outcome in the 29 binding-blocked sample functions | Before | After |
| --- | ---: | ---: |
| Original/native binding failure | 29 | 28 |
| Trusted, reached verifier | 0 | 1 |
| Verified | 0 | 0 |
| Native | 0 | 0 |

Newly verified **0**. `acpi_ex_add_table` advances from unresolved `_acpi_module_name.19054` to trusted with the next barrier **`native function acpi_ut_allocate_object_desc_dbg requires a complete memory contract`**. Native-call contracts remain VERIFY's work. The remaining **28** first failures are anonymous `.str.*` storage bindings, including `.str.12.20089` in `acpi_ut_get_region_name`. [results.csv](results.csv) records all 29 original and successor barriers and raw receipts. This is one semantic tier/barrier transition; diagnostic formatting differences are not counted as progress.

The baseline is the already completed current-main run on `927c92925af5d062e95127437ac73262fb41d424` with matched kernel `1891ea03e9496adcbdf9d227d85d8cb2728ef8a9`, passing Native49 source/configuration and all seven original boot capture allocations. Reuse those immutable source units and image, overlay only the two owned source changes, rebuild both affected production consumers (`kernel-globals.so`, `field-tool`), freshly lower/package/emit all 29 roots and load one new canonical KVM batch. All offered roots join to unique new load rows. This is a 29-function G replay, not a whole-class count or whole-image M2 measurement. It makes no claim about anonymous literal identity or later admissions.

## Focused unit and load controls

Extend the existing merged-storage C++ fixture to promote the renamed original C static to `WeakODRLinkage`. Its anonymous-only, conflicting-declaration, mutable-description and expression-description controls remain in the same fixture. On that identical merged input, the old production plugin binds **1** typed symbol and the repaired plugin **2**: a host regression with before/after receipts in [config.json](config.json).

The existing `test_named_alias` KVM function check passes: **4096 comparisons, 0 errors**, ordinary verified body, one validation of `alias_step`. Its differential adapter copies the proved original initializers into independent test-map storage and compares execution against the native oracle. This is not an in-place Linux/native-allocation execution test; actual native binding is checked separately on ELF/DWARF/BTF inputs and the production load replay. The pytest guest node passed in 99.25 seconds. The focused 29-root production load batch also completes, with exporter rc 1 from the 28 honestly retained binding failures. Its successful fallback is trusted, not Native or verified. No full test suite or `tools.eval measure` is run.

Tests and compiler inputs use a frozen committed SDK with only this repair and fixture overlaid, preserving peer drafts in the shared checkout. Memory was 20 GB available before the builds/guest. Compiler and guest scratch stays below 15 GB. The missing post-recovery pytest dependency was installed only in the workstream's temporary test directory and removed after the jobs ended.

## Cleanup and next work

The G step reclaimed **69357568 allocated bytes** from identical input deduplication and completed workstream-local compiler/test/verdict caches. Including the already completed pre-steering run cleanup, this turn reclaimed **665141248 bytes**. Current source/input paths, repaired production binaries, fixture outputs and raw receipts remain; no peer scratch was deleted.

E9 refreshes are stopped. The completed pre-steering run is not committed as another E9 refresh. Follow the new cadence only after own G/E code lands, at most once per six hours. Next continue G on exact original/native anonymous storage binding, then E extents and offsets. Anonymous-only descriptions do not identify a C declaration: the current mechanism deliberately leaves them unresolved rather than matching by bytes or installing replacement storage.
