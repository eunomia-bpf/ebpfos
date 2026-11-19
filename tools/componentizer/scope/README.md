The production `p-x86-lower` pass preserves indirect calls as `callx` and
records option C on functions using register calls. It emits no dispatcher,
target list or native stub, and requires no opt-in marker.
LLVM 18 already emits the instruction; the kernel checks the field's BTF
prototype and the x86 JIT emits one register-indirect call. The source's NULL
tests remain. Targets are unverified, and the metadata is an incomplete tier
record. The standalone `callx.cpp` command records the same assumption on
prepared IR without generating a native module.

```sh
python3 tools/compiler.py scope build-callx /var/tmp/ebpfos-p/scope-callx
/var/tmp/ebpfos-p/scope-callx source.bc callx.bc calls.json
```

The [complete class experiment and CSVs](../../../archive/experiments/compiler/p-callx-20261027/analysis.md)
separate compilation of the 2,205 original unresolved-target functions,
retained compiler outputs and bounded KVM execution controls.

The argument-scope tool generates experimental A/B contracts from kernel BTF,
source debug types and mandatory source accesses. It is outside the default
compiler pipeline. A uses an untrusted nominal object argument; B uses a
trusted argument only for an inferred interface with a mandatory source
access. Explicit source contracts and NULL-sensitive paths remain intact.
The ordinary verifier still has to accept every access, call and store.

`read_uses.cpp` inspects the prepared source from the separate A experiment.
It reports how the existing A parameters use pointers, using the compiler's
shared `chainReads` analysis, including loaded pointers and known callees.
It writes JSON lines and emits no IR. Its address-result conventions and
source classifications do not establish write authority, admission gains or
final function tiers.

```sh
clang++-18 tools/componentizer/scope/read_uses.cpp \
  $(llvm-config-18 --cxxflags --ldflags --system-libs --libs core irreader analysis) \
  -std=c++17 -O1 -o /var/tmp/ebpfos-p/scope-read-uses
python3 tools/componentizer/scope/test_read_uses.py \
  --tool /var/tmp/ebpfos-p/scope-read-uses
```

Build and check it on node disk:

```sh
python3 tools/compiler.py scope build /var/tmp/ebpfos-p/scope-arguments
python3 tools/componentizer/scope/test_arguments.py \
  --tool /var/tmp/ebpfos-p/scope-arguments \
  --btf .build/wk-link-image/image/vmlinux
```

The executable reads `IMAGE_BTF MANIFEST.tsv inventory|A|B|D OUTPUT_DIRECTORY`.
D (also named `D-record`) emits the CPU/context report without rewriting any
compiled program. Earlier metadata-writing diagnostics remain archived.
Each manifest row contains an ID, function symbol and plain or gzip LLVM
bitcode path, separated by tabs. JSON lines report all inputs, including
unsupported signatures. Changed variants go to the output directory; their
LLVM instructions are unchanged. `ebpfos.verifier.scope` records the applied
argument options and preserves earlier options. This metadata is candidate
preparation, not a complete function tier or an admission verdict.

`scope-arguments --records MANIFEST.tsv` reads the exact option metadata on
each selected definition without BTF lookup, transformation or bitcode output.
An absent or invalid record yields `verifier_scope_options: null`; an explicit
empty record yields `[]`. Valid A–F entries are sorted and deduplicated. This
does not infer options from a candidate count or infer admission from metadata.
`tools/eval/whole_image/scope_records.py` reads saved unit directories, emits
per-function CSV parts and both frozen-list summaries, and checks that the
input bytes stayed unchanged. Its `recorded_options` are preparation records;
final tiers, verifier outcomes and in-place bindings remain separate.

`replay_abi_metadata.cpp` runs the shared scalar and address argument lowering
on a manifest and reports whether the selected definition retains its exact
scope record. Its bitcode hash removes only that record, allowing paired
builds to detect other changes. `test_abi_metadata.py` reproduces both ABI
replacement losses and checks absent, empty, composed and invalid records.
Early x86 source inputs require explicit `--retarget`; the report records
that diagnostic retargeting. This isolated pass replay does not substitute
for the complete compiler, verifier or binding comparison.

The archived [scope_arguments.py](../../../archive/tools/eval/whole_image/scope_arguments.py) ran all compiled original functions
and wrote small CSV parts. Its config names the exact source census, BTF,
executable and worker count. Candidate counts cannot rank admission gains.
`scope_baseline.py` can replay the exact retained source inputs through the
snapshot compiler with the existing direct-mode recipe, then use the shared
whole-image linker and KVM loader. The experiment's current state and the
single-census handoff are in
[the analysis](../../../archive/experiments/compiler/p-verifier-scope-20261026/analysis.md).
Repository execution and coordination rules are in [AGENTS.md](../../../AGENTS.md).
The live module keeps the saved-data `read_rows` and `summarize` functions;
the archived scan/variant builder is outside the current command registry.
The companion old extraction builder is retained at
[scope_extract_variants.py](../../../archive/tools/eval/whole_image/scope_extract_variants.py).

`loops.cpp` prepares experimental E contracts from complete source loop
forests. It recognizes fresh volatile/atomic exit observations and pointer
walks advanced by loads through their carried cursor, alongside compiler-known
finite loops. Opaque calls, ordinary scalar observations, unresolved loops,
irreducible control flow and missing debug records do not establish a contract.
Every loop in a selected function must qualify. These shapes are candidates;
the native protocol supplies the progress assumption, not a termination proof.

```sh
python3 tools/compiler.py scope build-loops /var/tmp/scope-loops
/var/tmp/scope-loops --input original.bc --original original.bc --mode E \
  --report contracts.jsonl --output candidate.bc
python3 tools/componentizer/scope/test_loops.py \
  --tool /var/tmp/scope-loops --out results/source-loop-controls
```

Mode `inventory` emits source facts without adding contracts. Mode `E`
requires an explicit native-original input and compares the complete supplied
source module, including global initializers, helpers and independent producer
code. It ignores debug information, source filenames and preparation option
metadata; literal loop hints are compared by value despite debug rebasing.
A changed module carrying an existing E contract fails preparation. This
conservative comparison also withholds unrelated edits: shared-state effect
containment alone cannot transfer native progress. External bindings and the
source protocol remain assumptions; this comparison proves no termination.
Other function/argument tags and existing scope options are preserved. The
tool emits the generic `loop:kernel_protocol` BTF function tag and records E
as preparation metadata; actual verifier use and admission must be measured
separately. It inserts no executable instructions and is outside the default
compiler pending whole-image gain. [Source, KVM and progress/effects CSVs](../../../archive/experiments/u-imports/loop-contracts-20261026/analysis.md).

The bitcode writer preserves LLVM use-list order explicitly. The separate
`roundtrip.cpp` diagnostic compares detailed LLVM structural hashes and the
ordered ordinary SSA uses after serialization, including both frozen name
lists. It supplies no verifier or binding verdict. A noncanonical-order
fixture distinguishes preserving output from the old writer even when the
structural hashes agree. [Serialized-input checks and CSVs](../../../archive/experiments/u-imports/loop-order-20261026/analysis.md).

`E_present` reports the actual function tag separately from new declarations
and candidate selection. The archived
[scope_composition.py](../../../archive/tools/eval/whole_image/scope_composition.py) checked
C/E source preparation and F's original-type/field tables, including both
frozen name lists; its config supplies the source, BTF files and executables.
The [composition results](../../../archive/experiments/u-imports/scope-composition-20261026/analysis.md)
cover metadata and LLVM input preservation only. Pipeline ordering and the
progress assumptions are described in the
[protocol-loop argument](../../../docs/idioms/protocol-loops.md#preserving-the-native-premise).

`--image IMAGE_BTF INPUT.bc A|B OUTPUT.bc` inspects the original source before
preparation. This retains functions that failed the archived compiler; a late
scan of only successful units misses those possible gains.
`scope_source_arguments.py` records this complete source cohort. D records
actual typed per-CPU operations, their direct defined callers and synchronous
helper callback callers through
`SourceContext`; it does not remove context checks. Bitcode writing preserves
use-list order so adding metadata does not change instruction selection.

`build_open_field_calls.sh` builds the experimental C compiler. Its native
entry loads the callback from a typed owner field and calls it once, using
the source prototype and native target attributes. It excludes closed target
sets, volatile/atomic loads, intervening memory effects, incompatible layouts
and unsupported register ABIs. It adds no target guard. The generated import
has a BTF declaration. `scope_field_module.py` builds normal module
registration from the emitted macro data; ordinary compiler, linker and
verifier acceptance still have to complete. `scope_field_calls.py`
keeps source and prepared-unit scans separate.

The archived [scope_fixture.py](../../../archive/tools/eval/whole_image/scope_fixture.py)
built a synthetic module and ran the generated call site
in KVM using the shared guest. The fixture observes original callback results
and state; its checks are outside the generated native entry. Its failed
controls and successful test do not establish a Linux admission gain.
The archived
[`scope_codegen.py`](../../../archive/tools/eval/whole_image/scope_codegen.py)
compared compiled units before linking, and
`scope_report.py` joins candidate status and both frozen lists. An unmeasured
function keeps a pending tier; absent metadata never means fully proven.

`scope_field_calls.py --prepared-all` also inspects originals stopped by the
compiler. `scope_recompile.py` measures all changed units before/after under
one archived direct recipe and retains real code-generation failures. These
compiler-output deltas are separate from whole-image admission deltas.
The [registration and compiler steps](../../../archive/experiments/compiler/p-verifier-scope-20261026/registration/analysis.md) retain the module/context/owner controls and both frozen-name joins.

The archived [scope_follow.py](../../../archive/tools/eval/whole_image/scope_follow.py) continued finite ready-object loads while the full affected preparation ran. It saved each selected batch before loading, excluded completed cohorts, resumed saved IDs after restart, and stopped when the full affected measurement completed. Existing finite workers could finish first through `--after`; every completed batch got a paragraph and CSV. It used the existing offline verdict cache, loader and verifier settings. Its finite results do not establish whole-image gains or final function tiers. The current module retains the saved-batch publication functions; the current fixture module retains its saved-outcome reader. Neither launches historical workers or guests.

`scope_interval.py` accepts `completed_baseline: true` in its config after the
source census finishes. It then uses that census's independent body proofs
and actual successful loads, including functions proved in another load.
Completed preparation failures count as unavailable versions and retain their
compiler diagnostics and absent syscall returns. They are not verifier
rejections. The flag completes only the before comparison; the selected
after batches still establish no whole-image option order.

`scope_measure.py` also joins the actual paired compiler receipts after reading
completed measurements. It uses the same compiler-failure projection as
`scope_compile_failures.py`: successful compilation clears the old failure,
and a later compiler stop retains its own diagnostic. Counts for changed
instructions stay unknown unless measured; before counts are not carried over.
This reporting step preserves verifier outcomes and recorded scope options.

`scope_measure.py --resume-preparation-retries` resumes an interrupted host
retry pass in the selected `--jobs` pool. It requires saved retry membership
and refuses unfinished first-pass work outside that set. Completed preparations
and terminal retry failures are retained; remaining members receive their
unfinished retry, with no additional retry pass. This changes host scheduling
only, and preserves compiler inputs, command time limits and verifier settings.

`scope_failures.py` accepts `include_helpers: true` for a completed census.
It checks every prepared function has an outcome, then ranks original,
helper and combined first stops separately. Root load success follows the
actual syscall return; an independent body proof does not imply a root load,
and a zero return without a root proof does not admit the body. Missing load
records, preparation stops and actual body rejections remain distinct.

With `preparation_commands: true`, this completed-census reader also reads the
last saved host compiler command. Killed tools and recorded host timeouts get
separate failure classes. A later load or an independent body proof retains
its own outcome. This flag adds no compiler attempt or verifier result.

`tools/eval/whole_image/scope_input_replay.py` replays selected saved load
preparations with their original closure, driver placement and frozen
compiler. It retains the actual codegen input and compares the complete
control ELF to the saved object before a separate optional store-width
diagnostic. `--load-only` measures the prepared variants with the existing
loader and original permissions, including separately supplied optional F
rows. Its config names every input and selected function. This is a
measurement controller; it changes no default compiler or census recipe.
[Matched inputs and verdicts](../../../archive/experiments/u-imports/matched-inputs-20261026/analysis.md).

`tools/eval/whole_image/scope_loop_replay.py` measures a selected loop class
with frozen tools and existing native-source E declarations. The `prepare`,
`matched`, `fields` and `load` phases replay whole-image source preparation,
original source/compiled closures and driver placement before comparing the
actual controls to saved WK objects. `compile` is a separate independent-unit
diagnostic; it does not establish a WK repair when its controls differ.
The controller emits no loop contracts and changes no default recipe.
[Wave06 class, controls and verdicts](../../../archive/experiments/u-imports/wave06-loops-20261026/analysis.md).

The controller's `recompile` phase lowers both prepared inputs with the same
frozen compiler and compares them with saved unit objects. `effects` extracts
the selected native source bodies for the existing differential reader and
checker. Neither phase changes the source contracts or assigns a final tier.

`build_read_contracts.sh` builds the read-only `read_contracts.cpp` diagnostic.
It reports the existing address-result predicate for every definition, then
evaluates an annotation-free function scope inside the diagnostic process.
It emits JSON only. The view neither changes the compiler rule nor generates
a candidate. [Wave07 CSVs](../../../archive/experiments/u-imports/wave07-20261026/analysis.md)
retain the affected source class and both complete frozen lists.

`tools/eval/whole_image/scope_snapshot.py` combines explicit completed additions
with saved separate WK/A/B/C cohorts, retains actual compiler failures in the
before join and ranks first stops. Its output keeps incomplete before outcomes,
losses, original/helper counts and frozen subsets explicit. It supplies no
combined post-A–D whole-image result or final option order.

The address-result analysis now distinguishes the function-only protocol tag
from result annotations. Unknown/mixed function tags and annotated pointer
types retain their exclusions; the loop tag remains in emitted BTF. This
repairs E preparation without enabling E in the default pipeline.

The retired
[`scope_header_rebuild.py`](../../../archive/tools/eval/whole_image/scope_header_rebuild.py)
rebuilt the consumers of a changed header from
retained commands and two explicit source trees. The retired
[`scope_class_compile.py`](../../../archive/tools/eval/whole_image/scope_class_compile.py)
compares a complete selected source class, preserving every compiler stop.
[`scope_class_load.py`](../../../archive/tools/eval/whole_image/scope_class_load.py) uses the saved source/compiled closures, original
permissions and retained image for a separate KVM comparison; its config can
select observed failures and prior admissions while retaining all class
provider variants. Use an explicit kernel-build directory when the BTF file
is a symlink to a separately named retained image. Compiler and source
comparisons do not establish a whole-image gain. These two archived builders
are historical source records; current commands do not invoke them. The
metadata-only terminal-authority reader keeps its JSON writer locally and
does not import the retired loader.

The register-call ABI replay builder is also retained at
[`scope_callx_replay.py`](../../../archive/tools/eval/whole_image/scope_callx_replay.py).
The live `scope_codegen.py` keeps only the saved-ELF section reader used by
the existing object, BTF and trusted-tier reports. These report calculations
retain their original module paths and function bodies.

`build_compare_records.sh OUTPUT` builds the read-only `compare_records.cpp` diagnostic. `--inventory INPUT` reports every defined function’s actual scope record; `--compare MANIFEST` reads tab-separated ID, function, before path and after path columns. It reports the two records and a hash of the remaining printed LLVM IR, preserving use-list order, attributes and other metadata. Only function scope records and the textual ModuleID comment are removed for that diagnostic comparison; source_filename stays intact. Inputs can be plain or compressed. It emits no bitcode, assigns no final tier and establishes no compiler or execution-equivalence proof.

`tools/eval/whole_image/scope_audit.py` reads completed A/B/C comparison outcomes and reconstructs the named body-success union, including helpers. It checks changed bodies against their actual load witnesses, saved raw triplets and complete guest archives; successful root loads alone establish no body proof. Missing root-load receipts remain explicit. `--wait` audits each option when its complete comparison is available. The reader emits body counts, named changes and frozen source-name comparisons, without changing verdicts, defaults or tiers or replaying entry bindings.

The whole-image compiler's `--verifier-scope C` additionally records C on
the prepared image before extracting function units. Ordinary production
lowering records it without that flag. Both routes preserve the actual call
and leave prototype checks to the verifier; neither generates a native
interface module. These source metadata records do not establish final tiers,
whole-load success or entry binding. Historical experiments retain their
original compiler recipes separately.

`--verifier-scope D` records the existing CPU/context assumptions after all
functions have compiled. It invokes the shared C++ analysis on every emitted
unit, including helpers; follows actual typed KOperations, stock per-CPU/task
helpers, defined direct callees and synchronous helper callbacks; and writes
`scope/context-records.jsonl.gz`. It does not rewrite IR or BTF or change a
verifier verdict. Result rows carry `scope_context_options` and the operations
that require D, alongside the original preparation metadata. Missing original
metadata remains null. `verifier_tier` lists the recorded assumptions and
`verifier_tier_complete` remains false while the full compiler scope is
unrecorded; neither an empty list nor a successful root load is promoted to a
fully proven function. [All compiled functions and frozen/current source-list
checks](../../../experiments/archive/compiler/p-verifier-scope-20261026/current-source/D-compiler-integration/analysis.md).

`--verifier-scope A` applies the measured kernel-typed pointer argument rule
to the prepared image before per-function lowering. It uses the shared C++
compiler and retains its per-function argument report. A is explicit and off by
default: the separate whole-image measurement lost 270 body proofs net, including
304 losses, and one non-frozen function failed compilation at the BPF stack
limit. Every selected scope now triggers the read-only context/preparation
recording phase, even when D was not separately requested. That records the
actual source context assumptions used by the emitted code. It still preserves
missing historical metadata and withholds a complete tier. Combining flags is
explicit; the separate-option gains do not establish a composition gain.
[Source routing, complete loss report and frozen/current comparisons](../../../archive/experiments/compiler/p-verifier-scope-20261026/current-source/A-compiler-integration/analysis.md).

`--verifier-scope B` applies the measured mandatory source-invariant argument
rule at the same image stage as A. It is explicit and off by default: the
separate whole-image measurement gained five body proofs and lost 284, net
−279, while retaining every compiled function. The normal source output
exactly matches that experiment. If several options are requested, source
transformations run C, A, B in measured gain order, and the read-only D/context
recording follows compilation. No composition gain is inferred from the
separate results. [Routing and complete measured losses](../../../archive/experiments/compiler/p-verifier-scope-20261026/current-source/B-compiler-integration/analysis.md).

Every new whole-image batch now records emitted-unit scope information,
including when no source transformation option is requested. The read-only
compiler observer can establish an explicit empty tier for a small complete
class: integer arguments, an integer or void result, no memory operations or
external calls, no inline assembly or function annotations, and only listed
integer intrinsics/debug records. LLVM memory effects alone do not establish
context independence; `llvm.thread.pointer` is excluded. The original
preparation record remains absent where it was absent. A new body observation
is stored separately in `scope_derived_options`; only that positive observation
can produce an empty `verifier_scope_options` record and a complete tier.
A changed observation clears an older derived tier. Verifier admission,
source equivalence, execution and entry bindings remain separate. Unknown
records outside this class remain unknown, so the fully proven total is still
unknown. [Whole-image coverage and frozen/current source counts](../../../archive/experiments/compiler/p-verifier-scope-20261026/current-source/scalar-tier-records/analysis.md).

The read-only `body_scope.h` observation also completes empty emitted-body
scopes for integer functions with only private stack loads/stores, listed
integer/debug/lifetime intrinsics and calls whose defined scalar closure
qualifies. Unsupported callees propagate failure through cycles; weak
interposable functions and aliases remain unknown. Native calls, shared
memory, indirect calls, unlisted context intrinsics and nonempty preparation
records cannot establish this class. This is a sufficient scope class, not
a verifier, a stack-bound check or a termination proof. The ordinary verifier
still decides admission. `scope_derived_basis` distinguishes this observation
from the previous instruction-only rule; changed facts clear stale tiers.
The shared `scope_body_records.py` reader measures every compiled input and
ranks first scope-recording stops before enabling the rule. All four images
add four complete records each, with no changed bytes, new admissions or
entry bindings; no private-stack candidate occurs in the measured images.
[Whole-image candidates](../../../archive/experiments/compiler/p-verifier-scope-20261026/current-source/closed-scalar-inventory/analysis.md)
and [tier records](../../../archive/experiments/compiler/p-verifier-scope-20261026/current-source/closed-scalar-tiers/analysis.md).

The read-only `scope_argument_contracts` record observes compiler-owned
nominal object interfaces after lowering. The physical pointer, retained
source record and all parameter debug tags must agree. A requires the typed
object and inferred-read markers with exactly `arg:untrusted`; B requires the
typed object marker, exactly `arg:trusted` and the shared analysis of
mandatory source accesses. Explicit source-only, nullable, mixed, unused and erased
interfaces remain distinct. These are interface observations; they neither
prove a caller supplies the object nor complete the function's scope.
The shared `scope_argument_records.py` reports every compiled input and all
frozen lists without changing program bytes or verifier verdicts.
[Complete observation measurement](../../../archive/experiments/compiler/p-verifier-scope-20261026/current-source/argument-contract-inventory/analysis.md).

The normal formatter retains these observed profiles in
`scope_argument_options`, separately from preparation and D context records.
It includes them in the partial `verifier_tier` label while keeping the final
`verifier_scope_options` null and the complete flag false. Missing producer
fields remain unrecorded, and a new nonempty observation clears a stale empty
tier. This neither proves a native caller satisfies the contract nor invents
a scope record for another interface. The normal function and frozen-source
CSV writer preserves `recorded_scope_options` and `scope_record_complete`
without changing its existing complete-tier groups or proof/binding counts.
[Complete integration and normal report replay](../../../archive/experiments/compiler/p-verifier-scope-20261026/current-source/argument-contract-records/analysis.md).
