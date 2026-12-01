# Separate LLVM identities falsely rejected equivalent unit types

Identical named aggregate types parsed from different units can have different LLVM identities. Pointer identity between compiler objects is not a structural ABI or initializer comparison, and using it can reject valid separately compiled Linux definitions.

## What happened

On 2026-10-05 [3e191bc8](https://github.com/eunomia-bpf/ebpfos/commit/3e191bc8) repaired `component unit ABI mismatch: shared` for identical Clang `byval(struct payload)` signatures. The C++ linker compared complete IR shapes and ABI storage attributes before ordinary LLVM remapping. Twenty host result cases passed; changed field widths, packing and size still refused. One initial packing negative used three longs with no removable padding, so it did not actually change the ABI and was corrected. Raw: `results/lk-cpp-unit-types-20261005/`.

[b0875f30](https://github.com/eunomia-bpf/ebpfos/commit/b0875f30) repaired the corresponding immutable-data refusal, `component unit data type mismatch`: equivalent named-struct constants referred to different LLVM instances of the same symbol. Constant mapping into the destination type/name space allowed ordinary linking to coalesce them, while changed values, GEP flags/indices, symbols and writable duplicates still refused. Twenty host cases passed; intermediate missing-PIC and invalid-initializer fixture failures remained recorded. Raw: `results/lk-cpp-unit-constants-20261005/`. The full [LK status](../history/toolchain-before-end-state/lk-native-routes/STATUS.md) records no fresh KVM run, admission or timing for either repair.

The [named type-unit analysis](../history/data/lk-cpp-unit-types-20261005.tar.gz.md) and [refusal extract](../history/data/lk-cpp-unit-types-20261005.tar.gz.intended-refusals.csv) now retain the original ABI mismatch separately from corrected field/packing/size controls and import extension/alignment checks. The actual Clang fixture uses a padded `long, char, long` aggregate for the packing negative, rather than the original three-long shape that packing left unchanged. A negative must change the ABI under test before a refused comparison can demonstrate that check. These are historical host results, not fresh stock loads or kernel execution.

The [named constant-unit analysis](../history/data/lk-cpp-unit-constants-20261005.tar.gz.md) separates a malformed negative from the completed layout refusal. The intermediate changed-field initializer tried to initialize a `long` with `const long *`, and Clang stopped before the linker could compare it. The [host observations](../history/data/lk-cpp-unit-constants-20261005.tar.gz.host-observations.csv) retain that conversion error; the [completed refusals](../history/data/lk-cpp-unit-constants-20261005.tar.gz.intended-refusals.csv) separately retain changed value, referenced symbol, GEP index, actual layout and writable-state controls. The [101-line corrected fixture](https://github.com/eunomia-bpf/ebpfos/blob/b0875f30dcb560894caec00c30f2062d023f576e/tools/componentizer/component_link/test-unit-constants.py) adds the new padding initializer explicitly. A source compilation failure is not evidence that the intended linker contract detected a mismatch.

The corrected constant fixture compiles PIC bitcode before its shared host oracle and checks one emitted `settings` and `choices` object apiece. Those [ELF symbols](../history/data/lk-cpp-unit-constants-20261005.tar.gz.elf-symbols.csv) support within-object coalescing; they do not establish source-object authority, pointee lifetime, one loaded/JIT copy, or stock admission. The retained host addresses are constructed inputs, as the [synthetic-address extract](../history/data/lk-cpp-unit-constants-20261005.tar.gz.synthetic-addresses.csv) states. The separate [PIC lesson](pic-libbpf-shared-llvm-plugin.md) owns the failed oracle preparation.

## Root cause

The reports identify distinct identified-struct/symbol instances across separately parsed units. Inference: implementation identity was tested where source structure and ABI meaning were needed.

## Options and trade-offs

Rejecting every distinct instance prevents mismerging but blocks legitimate source units. Comparing names or sizes alone accepts incompatible layouts. Structural ABI checks plus LLVM's type/constant mapping cost compiler work while retaining widths, packing, dimensions, calling conventions, extension and alignment. They do not recover pointees hidden by opaque pointers or establish BTF layout versions. Identical mutable initializers also do not justify merging independent Linux objects. Immutable coalescing can save code/data; actual performance and stock admission require separate measurement. This fits today's LLVM C++ linker and source-object identity requirements.

## Decision and rule location

The linker used structural checks and ordinary LLVM remapping rather than textual or ELF repairs. [Design Types and layouts and Loading and linking](../../docs/design.md) own type compatibility and source data identity; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns the C++ compiler architecture.

## Notice it early

Parse equivalent Clang units separately and compare their emitted ABI and constants after remapping. Include genuinely changed padding, field widths, GEP indices and writable storage, checking that the negative fixture actually changes the intended property.


The same [boundary census/diagnostics](../experiments/p-asm-files/native-conditional-20261017/diagnostics.csv) reused image BTF across separately destroyed LLVM contexts and aborted after296 records with “Invalid size request on a scalable vector.” DataLayout caches StructLayout entries by context-owned Type pointers too;clearing only debug-type maps leaves stale entries when addresses recur. Recreate the per-module DataLayout cache. The corrected before scan matches all1,651 preceding independently parsed receipts exactly;this is a host census repair,not a product or verifier change.

The [October27 V nominal private-population scan/CSVs](../../experiments/v-linking/nominal-layout-20261027/analysis.md) observes the converse trap: LLVM merges unrelated C records with equal storage shapes, so the surviving LLVM struct name and all its uses do not define one C population. Matching Clang declarations to debug record/file/line identities and then checking actual global allocations separates one private record after all 1,032 configured C files are read. Member names must also match the paired AST: old metadata against the reordered source is a real refusal. This yields one source/IR candidate and compiled forward/reverse migrations, but zero production epochs; ordinary contracts still refuse all eighteen users.

The [October27 V private-record epoch/CSVs](../../experiments/v-linking/private-record-epoch-20261027/analysis.md) also requires the compiler's debug-prefix map when pairing AST and LLVM identities. Preserve the actual source filename and a separate mapped debug filename; the frozen source SDK and canonical debug tree are different paths to the same declaration. A focused control checks both names, while stale field names and unrelated equal-shaped records still refuse.

The [October27 V private helper contracts/CSVs](../../experiments/v-linking/private-task-routes-20261027/analysis.md) retain an actual helper2 refusal caused by numbered LLVM `rusage` labels in separately extracted native generations. Ordinary `llvm-link` of comparison copies followed by ordinary extraction gives the checker one common record representation; both compiled helper contracts then allow with three unchanged effects and zero changed-dependent memory effects. These copies are used only for comparison, with no instruction hiding, verifier rewrite or weakened rule. Source nominal member layouts still match both generations and original shared storage; a focused equal-shaped record permutation remains refused.
