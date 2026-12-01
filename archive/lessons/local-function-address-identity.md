# LTO suffixes did not identify the same source function

Instrumenting a native runtime can renumber local LLVM functions. Reusing a numeric suffix or matching only the base name can fail to find a callback or select a different translation unit's function; a source symbol and a callable image address need a real origin match. [I native-identity report](../history/toolchain-before-end-state/retired-takeover/experiments/i-indirect/typed-entry/README.md)

## What happened

The [original-C retention bulk/CSVs](../../experiments/p-asm-files/native-retain-frontier-20261014.md)
keeps public providers under their original external names while private bodies
receive unit namespaces.13 generic controls cover source origins, public-name
preservation and complete six-argument metadata; the call checker still limits
BPF arguments.62 candidates produce37 registered providers with25 refusals.
Raw `results/p-native-retain-frontier-20261014/` preserves actual source/member
selection and post-LTO inventory. No body-entry or differential claim.

The [retained-member bulk/CSVs](../../experiments/p-asm-files/native-retained-aliases-20261014.md)
resolves9 previously unmatched source candidates through the exact prior archive
replacement recipes, preserving older exports. Three complete providers register;
1 body/ABI refusal and5 source-origin refusals remain. All5,534 prior prototype
graphs stay unchanged;5,537 IDs register in KVM. Raw
`results/p-native-retained-aliases-20261014/` retains all member recipes and refusals.
An indexed output filename does not identify its owning C unit; the exporter
still checks the original definition, and capture-wrapper units are not guessed.

The [private C provider bulk/CSVs](../../experiments/p-asm-files/native-source-alias-bulk-20261014.md)
uses the owning C unit plus definition file/line/name to distinguish73 source
candidates across40 units;8 retained bodies gain stable namespaces and register,
while224 entries retain explicit refusals. Eight generic controls refuse other
units/header definitions/lines even when names/prototypes coincide. New-unit
BTF has FWD pointees that the linked image completes (for example `ns_common`);
word ABIs match but full new graphs do not, so no graph-equivalence claim.
All5,526 previous graphs match. Raw `results/p-native-source-alias-bulk-20261014/`
retains those differences, original-object export receipts and5,534/0 KVM
registration. No body entry/differential or caller-admission claim.

On 2026-10-05, the frozen c58 runtime's instrumentation left **44 dispatch-link failures** from renamed local symbols. [edf8f346](https://github.com/eunomia-bpf/ebpfos/commit/edf8f346) resolved source declarations using name, file/line and compilation unit against actual ELF function entries and DWARF, including header-local definitions. **5,232 definitions** resolved uniquely with **69 source-origin aliases**. Rebuilding the 44 failures cleared link; 21 then failed codegen, giving **743→766 compiled**, while retaining the prior objects unchanged. Raw: `results/i-native-identity-20261005/`. [I report](../history/toolchain-before-end-state/retired-takeover/experiments/i-indirect/typed-entry/README.md)

The matching-image four-vCPU KVM census attempted all 766 objects and still admitted ten. Those ten ran together with **637 compiled calls /zero fallbacks** and matching BusyBox output. The 23 newly emitted functions remained rejected at later BTF/import/open stages, so admission and running gains were zero. The recorded broader orchestration suite also retained five failures and one error; its focused test successes did not erase them. [I report](../history/toolchain-before-end-state/retired-takeover/experiments/i-indirect/typed-entry/README.md)

The October 6 3dce8ccc provider round first passed raw linker names instead of the existing C++ native identity table. Fourteen extern failures then hid later diagnostics, including thirteen distinct-kfunc-limit failures. The trial remains excluded under `trial-raw-linker-names/` in `results/u-providers-6531-20261006.tar.gz`. Corrected C++ identity input left no extern barrier and restored all eighteen call-limit failures. The final 1,006-root round loaded 791 objects and admitted 24, with the two can_vma_merge entries newly executing. The alias rule itself had no canonical calls to change, and concurrent ABI work contributed to the recipe; neither a lower call-limit count in the invalid trial nor the final gain establishes an alias-rule effect. [Whole 6531 provider report](https://github.com/eunomia-bpf/ebpfos/blob/3dce8ccc/archive/experiments/u-imports/PROVIDERS-6531.md), [3dce8ccc](https://github.com/eunomia-bpf/ebpfos/commit/3dce8ccc).

## Root cause

LTO numbering is an artifact of the particular linked module, not persistent source identity. Header functions with the same source name can belong to distinct compilation units. Inference: an address table from the uninstrumented naming space cannot resolve the instrumented space by spelling alone. [Archived dispatch design](../history/toolchain-before-end-state/indirect/README.md)

The diagnostic consumed linker spellings where the pipeline expected resolved native identities. The report establishes this wrong-input error, not a new failure of the source-origin resolver. Earlier extern stops censored later call-limit observations, as described in [earlier stops masking later failures](earlier-stops-mask-later-failure-counts.md). [Whole 6531 provider report](https://github.com/eunomia-bpf/ebpfos/blob/3dce8ccc/archive/experiments/u-imports/PROVIDERS-6531.md), [3dce8ccc](https://github.com/eunomia-bpf/ebpfos/commit/3dce8ccc).

## Options and trade-offs

Guessing suffixes/base names is cheap but can change Linux's callback identity. Rejecting every changed local name is safe but blocks valid source closure. Source-origin matching costs ELF/DWARF analysis and preserves exact callable identities; missing, inline-only or ambiguous origins must remain unresolved. The historical resolver supplied native addresses, not verifier pointer authority or target closure. Today's compiler must preserve actual source functions and compiled bindings without reintroducing native imports, and measure the resulting program's stock admission separately. [Archived dispatch design](../history/toolchain-before-end-state/indirect/README.md), [design](../../docs/design.md)

Using the already generated C++ identity table costs small orchestration work and keeps the actual source/image function correspondence. Raw linker spelling is simpler but does not supply the same mapping. Guessing suffixes risks wrong Linux callback identity; raising the call limit hides a separate stock rejection and is excluded. Current compiled linking must preserve source identity without reviving native dispatch. These corrected diagnostics establish neither a reduction in dynamic native calls nor a runtime speedup. [Whole 6531 provider report](https://github.com/eunomia-bpf/ebpfos/blob/3dce8ccc/archive/experiments/u-imports/PROVIDERS-6531.md), [3dce8ccc](https://github.com/eunomia-bpf/ebpfos/commit/3dce8ccc).

## Decision and rule location

The historical resolver refused ambiguous origins and used relative source paths across snapshots. Its native binding is retired. Today's [design Compilation](../../docs/design.md) requires complete source closure and typed mutable bindings; [CONTRIBUTING.md](../../CONTRIBUTING.md) requires real compiler/image identities and honest failures. General callback closure remains open.

U excluded the raw-name trial and used the existing identity table for the comparison. [Design Compilation and Loading and linking](../../docs/design.md) owns actual compiled symbols and source closures; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns raw failures and the current verifier rules. The wrong-input invocation was fixed; general compiled callback closure remains open. [Whole 6531 provider report](https://github.com/eunomia-bpf/ebpfos/blob/3dce8ccc/archive/experiments/u-imports/PROVIDERS-6531.md), [3dce8ccc](https://github.com/eunomia-bpf/ebpfos/commit/3dce8ccc).

## Notice it early

Include two translation units defining the same header-local name and rebuild with instrumentation that changes LTO numbering. Compare resolved callable ELF entries, preserve unresolved origins, and record the next load failure rather than counting a resolved address as admission. [edf8f346](https://github.com/eunomia-bpf/ebpfos/commit/edf8f346), [I report](../history/toolchain-before-end-state/retired-takeover/experiments/i-indirect/typed-entry/README.md)

Compare the expected identity-table columns and producer with the supplied file before a full replay. When later verifier failures disappear, inspect whether the same roots instead stopped at extern resolution; restore actual identity inputs before interpreting the later total. [Whole 6531 provider report](https://github.com/eunomia-bpf/ebpfos/blob/3dce8ccc/archive/experiments/u-imports/PROVIDERS-6531.md), [3dce8ccc](https://github.com/eunomia-bpf/ebpfos/commit/3dce8ccc).

The [native provider composition/CSVs](../../experiments/p-asm-files/native-provider-merge-20261015.md) records a later pre-LTO composition gap: the original-archive catalog lacked164 generated providers in the complete native image. Seven retained exports now merge into their owning LLVM units without replacing483 original bodies or443 initializers. Matching a private callee requires both its physical ABI/attributes and its source definition/owning unit; sixteen controls include wrong units and equal-name ABI changes. The KVM native/native family preserves one shared allocation over32,768 cases, with four original native functions retaining identical machine bytes. Raw `results/p-native-provider-merge-20261015/` keeps the derived units and commands. Complete image composition and source admission remain open.

The same [provider composition report](../../experiments/p-asm-files/native-provider-merge-20261015.md) now records four source-prototype negatives accepted by the initial physical-ABI-only merge: changed record layout, record name, field name and qualifier. Complete source DI graph comparison repairs all four; unknown descriptions and declaration-only callees refuse, with no pointer/layout cast. All seven real replay outputs remain byte-identical. The expanded recursive-record KVM family completes32,768 cases without differences;22 host refusal controls pass. No combined kernel image used the mismatched diagnostic imports. Updated raw/source extracts remain in `results/p-native-provider-merge-20261015/`.

The [bulk provider replay/CSVs](../../experiments/p-asm-files/native-provider-bulk-20261015.md)
exposes a handoff variant: the build selected one final artifact per original
C unit, but its provider CSV named producer intermediates. Three versions of
drivers/base/core.c could therefore be selected by a naive CSV consumer,
duplicating original storage. Before any combined image used that CSV, all
rows were corrected to the final owning artifact. An actual symbol audit
finds every one of92 selected providers exactly once in42 units. Retained
initial CSV and corrected owner audit are under results/p-native-provider-bulk-20261015/.
A producer's output is not a second owner; compose its exports into the one
owning unit before listing the link inputs. No wrong-owner image was built.

The [native import/storage replay and CSVs](../../experiments/p-asm-files/native-provider-state-20261015.md)
distinguishes a defined/private callee substitution from reuse of an already
present strong C external declaration. Exact physical ABI, semantic attributes
and symbol/storage contracts permit the latter without inventing a callee
body. LLVM MC checks differing module assembly for affected bindings; complex
assignments, weak references, versioning and parse diagnostics refuse. Retained
fs/namei exports contain empty module assembly while their owner has9115 bytes:
whole-text equality incorrectly blocked unchanged imports. Seven unique C
imports and current_task reuse clear8 dependency causes on5 provider candidates;
later failures remain. Mutable allocations require complete source-variable
identity and literal initializers; insignificant immutable byte pools match by
content, not .str ordinals. Relocation-bearing initializers still refuse.
The one frozen KVM native/native family completes32768 cases with shared state,
zero differences and46 host refusal controls. All106 composed provider graphs
match in image context; changing device layout rejects47. No new image or
scheduler admission follows from this evidence. Raw: results/p-native-provider-state-20261015/.

The [owning-unit ABI replay/CSVs](../../experiments/p-asm-files/native-owner-generation-20261015.md)
recovers56 of58 missing providers by applying existing exporters to the actual
original units, rather than importing separately regenerated capture bodies.
All29 touched units retain original code, attributes, assembly and2294
allocations. Seven helpers whose physical formals were already optimized away
reuse the existing source-formal proof under their declared provider names;
name selection changes no proof. Two missing contract/formal witnesses still
refuse. All162 common provider graphs match; no combined image or admission
is claimed. Raw: results/p-native-owner-generation-20261015/.

The [live-formal contract replay/CSVs](../../experiments/p-asm-files/native-live-formal-map-20261015.md)
closes the last2 of164 common providers using shared rules across all13
live-formal entries. __free_slab needs the existing exact unsigned Boolean
debug conversion in the body exporter; rht_unlock needs preservation of its
context_release expression, not an inverse numeric contract map. Both ABI
exporters now preserve supported context annotations only while their referenced
source formals retain names/types. Erased or changed references and unknown
annotations refuse. All164 parameter/result graphs match; the restored
function-level context tag is recorded separately. Original code/storage stay
unchanged, and one final native/native KVM family completes8192 result/store
pairs with no differences. Complete common IR is ready; SC image integration,
registration and WK source admission remain pending. Raw:
results/p-native-live-formal-map-20261015/.

The [common catalog replay/CSVs](../../experiments/p-asm-files/native-common-catalog-20261015.md)
finds a later encoding trap: pahole 1.31 groups dotted LLVM-private copies by
base spelling and drops descriptions at distinct addresses. On the same
Function values, 151 private copies receive unique C symbol/debug names only
after LLVM MC excludes assembly references/bindings; no numeric suffix identifies
a source function. Address retention is independent of checked-call permission.
Retaining addresses after optimization cannot undo fastcc/dead-formal specialization:
five interfaces in three original C units are restored by retaining them before
standard LLVM prelink optimization, generating ABI exports first. Inline providers
stay in native_inline.c; retaining header copies created ambiguous public BTF.
A declaration embedded in an owning C unit can supply assembly prototype metadata
only after stripping unrelated code/data/asm and refusing an actual C definition.
All 5895 IDs register in KVM, but strict prior graph differences and the unsupported
stock exception load remain explicit. Raw: results/p-native-common-catalog-20261015/.

## An appended diagnostic duplicated a header-local function, 2026-10-16

The [PP file-mapping run/CSVs](../archive/experiments/pp-process-versions/file-analysis.md)
first fails native BTF linking at `missing original code symbol mmap_write_unlock`.
The appended diagnostic and retained aggregate both emit a local definition
under that name; the retained native declaration expects its existing instance.
Raw `results/pp-file-image-20261016-01/` keeps both symbol inventories and the
failed link. Namespacing only the diagnostic's private header instance before
compilation leaves the retained definition/registration intact. Image `-02/`
links and the separate native/compiled guests pass. Do not resolve this sort
of collision by choosing an arbitrary same-named local function or dropping
an existing registration. This is diagnostic translation-unit naming, not a
change to the compiled policy or a verifier relaxation.

The [V operations-map execution and CSVs](../../experiments/v-linking/operations-entry-20261027/analysis.md) find the same namespace distinction in distilled module BTF: a compiled .BTF_ids custom-structure value of 80 is not its live module type number. File methods switch, while the custom table stays native. The shared btf_module_type_id helper reuses the kernel module BTF relocation once at initialization, as kfunc/struct_ops registration already does. The final guest switches both table types; no numeric equality between compiled and live IDs is assumed and no selector is added to method calls.

The [scoped caller repair](../../experiments/v-linking/l9/scoped-callers/analysis.md)
reproduces the same identity loss before Source compilation. The existing
archive resolver accepted source units, but caller intake passed bare Native
names. Equal static names therefore produced ambiguous recipes. Supplying the
units exposed a second error: private-member edges were also joined by bare
Native names and pulled in the other unit's holder. The existing reader now
propagates each actual Native owner's unit and declaration through DWARF, IR
and inlining-record copies; partitioning and caller recovery reuse those
identities. A direct method change stays local, while a shared inline change
still recovers its other holder. Missing identities remain input obligations.
Fresh Source dispatch and workqueue KVM regressions pass, without establishing
complete mutable/deferred holder inclusion or static verifier admission.
