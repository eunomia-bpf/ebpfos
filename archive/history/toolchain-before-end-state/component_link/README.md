# Component linking

Rules: [CONTRIBUTING.md](../../../../CONTRIBUTING.md). Integration and measured limits:
[LK](../../../experiments/lk-component-linker/STATUS.md).

The product toolchain is LLVM C++ ([design](../../../docs/design.md#kernel-versus-toolchain)).
`link.cpp` owns manifest resolution and IR member extraction. The removed
Python planner and bridge/package generators are not product dependencies.
The interrupted Python-dependent prepared-unit prototype was reverted; its
completed KVM run is retained as historical evidence in LK's report. Current
unit assembly consumes the C++ cut and C++-emitted entries directly.

`--cohort functions.tsv` selects an execution set without assuming compilation
or stock admission. It replaces `--coverage`, requires only the `function`
column and reports `coverage_status=not_measured`; per-function measured counts
are zero. Membership, contracts and dependency/SCC planning still run in C++.
The LK `cohort.py` command now only forwards inputs and reports this plan;
its old Python graph planner and generated-route execution path are removed.
For measured cut derivation, continue to supply `--coverage` and actual units.

With `--derive-cut-components`, `--cut-selection compiled` groups unassigned
compiler-emitted functions before independent admission. The default remains
`admitted`. This lets the compiler attempt a linked group when a native import
or a lost caller fact prevents a per-function admission; it grants no linked
admission and does not automatically change member linkage. R's explicit
`compiler_emitted` column controls eligibility when supplied, so compiler-side
link failures with no object stay excluded. Existing M3 assignments remain
boundaries, and the derived manifest records `cut_selection`. These call-graph
groups retain unproved ownership. The LK cohort adapter forwards the choice.
`test-compiled-cut.py --linker LINKER --splitter CUT --btf-versions BTF-TOOL
--work BUILD --out RESULTS` emits a real native-cut fixture before admission;
rerun with `--console GLOBAL-STOCK-CONSOLE` to drive the C++ caller-context
retry. Its two existing syscall entries are an execution diagnostic, not all
three manifest exports or a published component package.

`--provider-components available.txt` supplies component IDs eligible to resolve
imports. An empty file preserves outside calls as native candidates requiring
U's counted transition and ordinary native authority checks. Without this option,
the diagnostic plan considers all manifest exports. Availability changes neither
M3 membership nor export contracts: multiple available owners, stale BTF function
types and unequal type versions still refuse; a bad available contract never
silently falls back to native. IDs name prospective providers, not proof of stock
admission or live publication. Use the same file for compilation and compiled
collection checking; actual represented imports still require matching provider
objects. General L1 import emission remains unfinished. The LK build, cohort and
collection-run adapters forward the file; C++ performs selection and ordering.
`test-provider-components.py --linker LINKER --splitter CUT-SPLITTER
--indirect-plugin INDIRECT --btf-versions BTF-TOOL --work BUILD --out RESULTS`
checks real cut/dispatch native counters and actual ELF/BTF collection closure.

For a measured global-member rejection, `--caller-context-retry SYMBOL --input
lowered.bc --out retry.bc` changes one existing global `.text` subprogram to
static LLVM/BTF linkage. It preserves bodies, signatures, data and all other
linkage; it refuses program roots, typed publication boundaries, declarations
and already-static functions. This standalone mode does not re-extract or
optimize the component. Normal `llc` emits the retry; a fresh stock load must
establish admission. `test-caller-context.py --linker LINKER --btf-versions
BTF-TOOL --work BUILD --out RESULTS` checks unchanged executable sections,
binary signatures/linkage and boundary refusals. The LK `retry-policy.py`
adapter only reads verifier logs and C++ policy reports and invokes those tools;
its former source-text and ELF repair path is removed.

Explicit stock preempt/RCU scope placement also consumes native-cut
`direct-native` inventories when their constant address matches
`--native-addresses`. A runtime callback candidate or a mismatching identity
does not establish a scope operation. Native declarations retain their scope
identity after address conversion; selected component imports and compiled
definitions do not acquire a native effect from their spelling. This changes
member policy and the joined-pair report without rewriting calls, counters or
bodies. `scope-inventory --native-addresses symbols.tsv` uses the same rule.
Other native effects, including new BTF context-pair wrappers, remain outside
this explicit-effect analysis; stock verification remains required.
`test-scope-policy.py --linker LINKER --scope-inventory INVENTORY --build BUILD
--out RESULTS [--before OLD-LINKER]` checks native-cut replay, identity
negatives and report-independent policy. I's fault lowering can independently
make those members private, so restored planner pairs alone imply no admission
or composed gain.

Typed callback inventories naming local members pass through the linker to
I's ordinary `ebpfos-indirect-dispatch`. LK checks each selected member's call
ABI and native-address record, keeps the complete candidate inventory and
runtime pointer, and retains metadata-only member bodies through `globaldce`.
This includes static members from explicit authoritative units. Dispatch
releases the `ebpfos.cut.retain` roots after emitting real direct calls;
native candidates keep I's counted transition. LK only restores a
`direct-native` single-target edge after checking its constant address.
Resolved cross-component candidates carry `ebpfos.component.import.targets`
contracts on the call inventory. They survive removal of metadata-only
declarations by `globaldce`; dispatch recreates the typed declaration and marks
the direct call `ebpfos.component.import`, with an empty section. Runtime
address selection and the full candidate list remain intact. Legacy U bound
names and I export maps cannot override these checked contracts. Native
alternatives retain their counters. Actual L1 entry emission remains open:
an object with pending declarations refuses libbpf open instead of loading
them as native kfuncs. The graph reports `component_indirect_entry_pending`.
`test-indirect-imports.py --linker LINKER --splitter CUT --plugin INDIRECT
--btf-versions BTF-TOOL --work BUILD --out RESULTS` checks a real mixed cut,
replacement results, native counters, address/ABI/contract refusals, unchanged
caches and emitted BTF. Optional `--before OLD-LINKER --before-plugin OLD-I`
reproduces the former refusal and legacy-map wrong result. Its late linked
provider object is an ordinary in-program oracle, not installed L1 binding.
U's `u-bound-imports` pass also preserves marked component declarations,
including its automatic optimization callback and native IPI effect rule.
Native-only declarations keep their existing lowering. Add `--bound-plugin
U-PLUGIN [--before-bound OLD-U]` to the callback test to reproduce both wrong
replacement results and uncounted native calls after a legacy rebind. The
host aggregate builds this C++ plugin and exercises the current-only path.

The graph labels pending local edges `compiled_indirect_candidate`. Layout
adds `reachability`: `candidate_upper_bound` when a reachable inventory still
requires dispatch, otherwise `direct`. These candidate copy counts include
potential targets and are not measurements of emitted or executed bodies;
the build report carries `planned_reachability`. Actual loaded FUNC records
and stock verification remain the admission evidence. `test-indirect-members.py`
uses real C++ candidate discovery, native cutting and dispatch, global/static
and explicit-member controls, unchanged caches, missing-address/stale-ABI
refusals and counted mixed native dispatch. Arguments: `--linker LINKER
--splitter SPLITTER --plugin INDIRECT --work BUILD --out RESULTS [--before OLD]`.
The LK `run-indirect-members-kvm.sh IMAGE RESULTS` runs its three context-free
objects as raw-tracepoint diagnostics on four CPUs; it does not publish native
component entries or substitute BusyBox functions.

Use `--public-api-out public-api.tsv` with IR extraction to retain its data
interfaces through downstream LLVM internalization. C++ lists defined global
functions, `.maps` definitions and license data (`symbol`, `kind`); the build
driver consumes that table instead of selecting public functions itself. Maps
use `llvm.compiler.used` for retention. `llvm.used` caused LLVM to emit a
separate `.maps` section per map and libbpf refused the linked object with
`bad map relo`. Native writable state still needs one binding; this does not
rename or coalesce duplicate native mutable state. Maps introduced after extraction
remain the lowering producer's responsibility (I's
`ebpfos-route-finalize-maps` runs after internalization).
`test-map-exports.py --linker LINKER --work BUILD --out RESULTS` checks two
actual linked maps, ordinary codegen/internalization and libbpf opening;
`--before OLD-LINKER` records the failing previous C++ implementation.

The entry publisher marks its private pointer-result map and BTF type-ID
declaration with `ebpfos.entry.private` (source symbol). Unit assembly gives
that storage a stable per-source name, updates its BTF variable name, and
preserves the type-ID relocation kind and the entry's pointee metadata.
Two pointer entries can therefore retain distinct maps and different pointer
types in one object. This applies only to compiler-declared private storage;
unmarked native writable-state conflicts still refuse. Existing unmarked
publisher outputs are not guessed or repaired. `test-private-storage.py`
checks actual C++ publishers, distinct binary BTF pointees, libbpf opening,
the previous collision and input-order stability. Its arguments are
`--linker LINKER --plugins ENTRY-PLUGIN-DIRECTORY --btf-versions BTF-TOOL
--work BUILD --out RESULTS [--before OLD-LINKER] [--bpftool BPFTOOL]`.

`build.sh LINKER [PLUGIN]` also builds `subprograms.so` beside the linker by
default. After lowering, before BPF codegen, run:

```sh
opt -load-pass-plugin=.build/lk-component-linker/subprograms.so \
  -passes=ebpfos-component-subprograms,verify lowered.bc -o final.bc
```

Compiler-private helpers need ELF FUNC symbols for libbpf relocation. This
C++ rule retains them with internal/static linkage and named integer/pointer
lowered-ABI BTF. Static verification keeps caller facts; executable bodies are
unchanged. Existing producer-supplied signatures retain their types and gain
missing parameter names required by kernel BTF. Other helper ABI shapes need
producer metadata; this pass does not recover native pointer interfaces.
The prepared unified recipe builds this same C++ plugin from its frozen
revision and runs it after map finalization, before entry ABI validation and
codegen. R's recorded `cputime_adjust` object omitted the MC division helper's
symbol and failed call relocation. Finalization preserves both executable
sections byte for byte and exposes its actual stock pointer-argument rejection;
it does not gain admission. `test-unified-subprograms.py --config RECIPE --units
UNITS --function NAME --plugin PLUGIN --work BUILD --out RESULTS
[--reference-object RECORDED-OBJECT]` rebuilds that real cached unit with and
without the finalizer, compares executable bytes and added local symbols, and
optionally requires exact reproduction of the recorded ELF. This is a host
compiler diagnostic; matching-image KVM supplies actual load verdicts.
`link.cpp` applies it during extraction; the late standalone invocation catches
helpers introduced by lowering. `build-component.py` launches that invocation
automatically (`--subprograms-plugin` overrides its sibling-plugin default).
`test-private-subprograms.py --plugin PLUGIN --lifter P-MC-LIFTER
--btf-versions BTF-TOOL --build BUILD --out RESULTS` checks the actual division
lifter's emitted local symbol, named static BTF and unchanged executable bytes.

Compiled collections also use that C++ resolver:

```sh
.build/lk-component-linker/link --manifest manifest.json \
  --linked-components components.tsv --image-btf matching-vmlinux \
  --plan-out load-plan.json
```

The TSV has `component`, `object`, `entry_pairs` and `inventory` columns. File
paths resolve relative to its directory. C++ checks each object's actual typed
exports and represented source imports against the manifest and image, refuses
incompatible contracts or missing dependencies of actual imports, and writes
`linked_collection.components` plus its dependency-first SCC order. The input
row order has no effect. Each `export_check.component_import_symbols` records
the actual checked imports used for this order; unused manifest imports do not
require another object or create a cycle. The top-level `dependency_order`
still describes the full manifest. Future lowered L1 thunks require emitted
binding records rather than source-import BTF. Represented source imports must
have extern FUNC linkage; a defined global/static member is a local subprogram,
even when another component exports that source symbol. A refused manifest
binding absent from the object stays a full-manifest diagnostic. A represented
refused import fails both standalone object and collection checking.
Native candidates retain the counted-U requirement;
planning does not bind them. Cyclic groups retain `stubs_first`, and replacement
rebinds the exporter handle without reloading importers. These are compiler
plans, not runtime binding, stub installation or epoch-publication evidence.

`archive/experiments/lk-component-linker/run-planned-components-kvm.py` passes this
ordered list to the stock admission runner; Python computes no graph, contract
or membership policy. It does not publish or execute the admitted components.
`test-collection.py --linker LINKER --btf-versions BTF-TOOL --out RESULTS`
exercises actual Clang ELF/BTF, dependency closure, contract refusals, reversed
input order, unused manifest edges and actual cyclic schedules on the host.
`--before OLD-LINKER` records the former unused-dependency refusal.
`--before-extern OLD-LINKER` records the previous absent-contract refusal,
false dependency on a copied member, and standalone acceptance of a refused
actual import. All controls use actual Clang ELF/BTF without object changes.

Early native-global binding retains its original source section in
`ebpfos.native.section` LLVM metadata. U's machine pass consumes that fact for
per-CPU storage even after the ELF section becomes `.ksyms`. Otherwise linked
units lose per-CPU instruction lowering. The metadata carries no native address
or copied initializer. `test-percpu-binding.py --globals-plugin GLOBALS
--machine-plugin MACHINE --out RESULTS` checks that early/repeated and normal
late binding emit identical executable bytes, while unclassified gs storage
still fails codegen.

`link.cpp` extracts one member set from source LLVM IR before native-import
lowering. A member's body occurs once in the object, remains a non-inlined BPF
subprogram, and retains its source signature. Members default to global;
`--static-members symbols.txt` selects caller-context verification for members
whose independent global verification fails. Members with modelled caller-held
preemption/RCU effects are static regardless of whether `--scope-joins` is
requested; that option only writes
placement evidence. Program roots and typed component exports remain global
boundaries, so an unmatched scope at a boundary still faces stock rejection.
Equal-depth branches retain alternative opener/closer sites instead of making
the member unresolved solely because site identities differ. Pair combinations
are placement candidates; correlated alternatives can overapproximate feasible
pairs. They are not an execution count or a proof. `test-scope-effects.py
--inventory SCOPE-INVENTORY --out RESULTS` checks both alternatives and unresolved
unequal depths, loops and recursion. `test-scope-policy.py` accepts `--source`
and `--expected-joins` for the branch fixture; default controls retain two pairs.
Cycles, unequal exits and unmodelled native effects remain unresolved. ELF
visibility is explicitly default: libbpf otherwise demotes hidden globals to static, including Linux IR
definitions. The linker updates debug linkage to match the selected policy.
Members without source debug
signatures are refused instead of producing apparently global ELF functions
without the BTF needed for independent checking. Referenced data remains IR
for the existing state lowering; outside functions remain imports. This is not
a native-state rebinding mechanism. Run P/U and the ordinary BPF backend on the
result; linked admission still requires the stock verifier.

Extraction preserves outside functions' source debug signatures as declaration
records. LLVM's body deletion and module cloning otherwise drop those attachments,
leaving native `.ksyms` imports without extern FUNC BTF. Definition-only flags and
compile-unit ownership are removed from the declaration; its prototype is retained.
`test-import-debug.py --linker LINKER --out RESULTS` checks both extraction paths
through actual BPF codegen, libbpf BTF inspection and object opening. A pending
component import still needs L1 lowering and is not made a native kfunc by this fix.

```sh
sh tools/componentizer/component_link/build.sh .build/lk-component-linker/link
.build/lk-component-linker/link --input source.bc --members members.txt \
  --entry component_entry --out component.bc --graph calls.tsv
```

`members.txt` contains exact LLVM function symbols, one per line. Repeat `--entry`
for every existing component entry; their original program sections are preserved.
`--entry-debug` adds missing BTF/debug metadata for generated `int(void *)`
entries, including call locations, without changing member instructions.
Without entries, output is callable member IR
for S's entry generator, not a loadable program. `--scalar-diagnostic` instead
generates a syscall carrier with selector plus five scalar arguments and a
scalar output. `--scalar-entries` generates a separate diagnostic entry per
selected member. Both refuse pointers, aggregate signatures, varargs, or more
than five arguments; it is not a live Linux-object route. `--inventory` reports
which requested members this diagnostic can call without altering signatures,
and native linkage/address-taking/inside and outside direct callers. These
fields let the real-argument route generator distinguish component entries
from internal members before extraction. Entry selection is independent of
measured global/static member verification policy.
Do not infer ownership from successful linking or synthetic invocation.

The same executable consumes M3's JSON or gzipped manifest and optionally
joins a per-function census TSV. No generated member file is needed:

```sh
.build/lk-component-linker/link --manifest manifest.json.gz \
  --coverage coverage.tsv --plan-out plan.json
.build/lk-component-linker/link --manifest manifest.json.gz \
  --component component_id --input source.bc --entry component_entry \
  --plan-out plan.json --out component.bc --graph calls.tsv
```

`--component` selects **all** `member_functions` of that manifest component;
the selected cohort members in the report do not truncate its definition set.
It replaces `--members` and the historical `--component-imports` mapping.
With no `--input`, the executable only writes the diagnostic plan; `--out`
is also accepted for that plan-only mode. `--coverage` is optional and needs
`function`, `bpf_codegen` and `verified` columns, or M2's unified `function`,
`first_failure_stage`, `first_failure` and optional `pending_stage` columns.
Pending load is not admitted; publication/substitution/workload outcomes follow
stock admission. Completed unified rows have no failure or pending stage.
When unified rows contain `compiler_emitted`, only `1` counts as emitted BPF;
`0` and unmeasured/empty fields do not. A compiler-side link failure and a
libbpf relocation failure can share the `link` stage, so stage inference would
count pre-codegen failures. Older tables without the explicit column retain
the legacy stage inference. This changes census accounting, not admission,
member selection or contract resolution.
Its pass counts remain census facts, never linked admissions. Without it, census selections/counts are empty;
the full import graph is still resolved.

When admitted census functions have no M3 membership, C++ can derive diagnostic
groups directly from their actual LLVM cut units:

```sh
.build/lk-component-linker/link --manifest manifest.json \
  --coverage end-to-end.tsv --units functions.tsv --image-btf matching-vmlinux \
  --derive-cut-components --cut-manifest-out diagnostic-manifest.json \
  --plan-out plan.json
```

Only admitted, unassigned functions enter this fallback. Direct calls and
`ebpfos.indirect.targets` LLVM metadata supply the graph; weakly connected
groups retain every selected member and use binary image BTF for exports.
Missing units or non-unique export BTF are refused. Existing M3 memberships,
including ambiguous and incomplete groups, remain unchanged. The appended
`cut:*` groups carry `ownership: unassigned_callgraph_diagnostic`; they grant
no field authority and do not increase the ownership or running metric.
With no `--component`, units supply graph evidence only. The emitted manifest
can then feed ordinary `--component ... --units ...` assembly. Recompile and
stock-load that actual linked form; the discovery census does not admit it.
`test-cut-components.py` exercises native-cut metadata, binary BTF, unified
outcomes, complete membership retention and missing-unit refusal.

Graph discovery also follows actual calls through reachable definitions marked
`ebpfos.cut.retain`, including typed candidate inventories. A retained private
helper is a local body; its callees supply the real graph edges. Previously the
root-only scan invented a native import for that helper and omitted the real
callee's component dependency. Admitted roots and M3-assigned functions remain
graph boundaries even when a caller cache contains a retained provider copy.
Traversal visits each body once; it is graph evidence, not permission for
recursive BPF calls. Ordinary unmarked closures are not expanded.

Derived groups report those private bodies in `retained_local_functions`.
This is diagnostic cache evidence, separate from census `member_functions`
and exports: it neither assigns their ownership nor requires independent native
BTF entries/authoritative units for them. Normal assembly retains them from
the root cache. `test-retained-graph.py --linker LINKER --splitter SPLITTER
--btf-versions BTF-TOOL --work BUILD --out RESULTS [--before OLD]` checks an
actual two-level cut, grouping, M3 import resolution/order and unchanged inputs.
Optional `--entry-plugins DIRECTORY --state-plugin GLOBALS` checks the actual
two-entry build pipeline; `--indirect-plugin INDIRECT` checks candidate traversal.
Retained verified providers still use their own authoritative units when
selected. Stock admission and a matching-image execution remain separate.

The actual typed-export object can feed the same C++ planner directly, without
generating a historical package or Python interface file:

```sh
.build/lk-component-linker/link --manifest manifest.json --component component_id \
  --linked-object linked.o --entry-pairs pairs.tsv --image-btf matching-vmlinux \
  --plan-out object-plan.json
```

`pairs.tsv` is the linker's `--entry-pairs-out` table. Every declared export
must have one source/admission-root/typed-export pair; extra pairs are refused.
The root needs actual global FUNC BTF. With `entry_mode=typed-export` (the
default for legacy tables), its typed export also needs global FUNC BTF.
`typed-pointer-context` instead checks a static struct-pointer helper: I's
publisher exposes the global context root and retains pointer identity through
its typed result map. The helper's
prototype and interface layout versions must match the manifest and binary
loading image, including scalar width/signedness and the component's shared
versions. This checks the emitted boundary, not compiler-private member ABIs.
Unknown or mismatched versions are refused. `linked_object_check` records this
host contract result; it is not stock admission, export reachability, publication
or execution. No ELF bytes are changed. `build-component.py` runs this check
after BPF codegen and before libbpf opening, with an `export_contract` failure
stage. `test-linked-btf.py` uses actual Clang ELF/BTF positive and negative
controls; the existing binary package checks remain available below.
Actual object interface versions follow each function's signature-referenced
BTF IDs. Unrelated records with the same C tag in another cached unit do not
change that interface. Different referenced versions within one signature
still refuse, as do mismatches with the manifest or loading image. Published
M3 hashes and component shared-type checks are unchanged; no record is
renamed, dropped or selected by matching the expected hash.
`test-interface-records.py --linker LINKER --before BEFORE-LINKER
--btf-versions BTF-TOOL --work BUILD --out RESULTS` compiles actual separate
C units containing same-tag records and checks export/import matches and
refusals. Its stock-verifier result is reported separately from contracts.
Static scalar helpers and unknown entry modes refuse. `pointer_context_exports`
reports how many checked helpers use the context backend; it does not establish
runtime map/result transport. `test-pointer-units.py --linker LINKER --plugins
I-PLUGINS --btf-versions BTF-TOOL --out RESULTS` exercises actual mixed
pointer/scalar C++ units, ELF linkage, retained map BTF and these contract checks.

I's `typed-native-context` mode handles wide and native `byval` signatures.
Its pair has an empty `typed_entry`: L1 invokes the verified context root,
and no private packed helper is a native export. C++ checks the root's actual
global FUNC BTF (`int(pointer)`), its exact `fentry/<source>` ELF target, and
the manifest's native prototype/type versions against binary image BTF.
This is a checked-root contract, not a claim that the root has the native
function prototype. Stock verification and L1's argument model still apply.

Assembly carries compiler-selected caller-context policy independently of
temporary LLVM symbol linkage. That lets a static authoritative body satisfy
another unit's earlier declaration instead of being renamed by LLVM. Wide
members remain static; by-value bodies folded into their roots by I's normal
LLVM inlining appear as `inlined_entry` in `--layout`. That row counts their
per-entry source placement without inventing a separate BTF FUNC record.
`test-native-context.py --linker LINKER --plugins I-PLUGINS --abi-plugin ABI
--btf-versions BTF-TOOL --work BUILD --out RESULTS` exercises actual mixed
scalar/wide/by-value entries, packed private calls, image contracts, wrong
targets and eight host comparisons. `--before OLD-LINKER` records the old
missing context pairs/global-wide policy. The LK experiment's
`run-native-context-kvm.sh` additionally runs the linked output against I/S's
existing native eight-word oracle, including rebind, fault and rollback.

For selected packages already on disk, the same C++ planner accepts a directory
list directly:

```sh
.build/lk-component-linker/link --packages packages.txt --plan-out bindings.json
.build/lk-component-linker/link --packages packages.txt --image-btf matching-vmlinux \
  --plan-out checked-bindings.json
```

This diagnostic mode replaces `--manifest` and does not extract IR. It reads
`entries.tsv`, optional `members.tsv`, `interfaces.json` and optional
`component-contract.json` itself. Only published entry symbols can bind an
import; copied private members in different packages are not competing exports.
Unbound/local imports, duplicate exports and unequal contracts are refused.
`load_order` indexes the directory list in dependency-first order; cyclic SCCs
remain stub-first schedules, and replacement rebinds the exporter handle.

With `--image-btf`, selected packages also check **actual ELF** member and import
bridge signatures with libbpf's binary API, native interface/shared layout
versions, and the historical void/status-output private ABI's exact original
arguments and signed 32-bit status layout. Other private ABI changes are refused.
`package_image_check` records successful diagnostics; none of these checks loads
or admits a program. The historical `package-plan.py` API is now subprocess/JSON
orchestration only, with no dependency on the deleted planner or text BTF parser.
Its runner still uses the former diagnostic route, not the direct-entry product
path. Override `LK_LINKER` to use a different built executable.

For input containing R's C++-emitted entries, select them by their structured
LLVM metadata instead of creating entry-name files or parsing IR text:

```sh
.build/lk-component-linker/link --manifest manifest.json.gz --component component_id \
  --compiled-entries --input with-entries.bc --out component.bc \
  --graph calls.tsv --entries-out entries.tsv
```

To assemble already-cut per-function units, replace `--input` with `--units`:

```sh
.build/lk-component-linker/link --manifest manifest.json.gz --component component_id \
  --units prepared-units.tsv --compiled-entries --out component.bc \
  --native-addresses native-addresses.tsv --native-btf-functions native-functions.txt \
  --graph calls.tsv --layout layout.tsv --entries-out entries.tsv
```

The TSV has `function` and `unit` columns; extra census columns are ignored.
Relative paths resolve against the TSV directory. Orchestration supplies each
member's C++ entry-emitted bitcode before dispatch/private ABI packing. All
manifest members require their own unit; a caller's copied closure is never
used as another member's definition. LLVM's C++ linker merges those definitions,
namespaces entries using their source symbol, and restores single-target
`direct-native` calls to members after checking native addresses and actual
call/member ABI, including calling conventions and ABI attributes. Those calls
lose native dispatch metadata. Outside edges retain the usual contract/native
binding path. Identical constant data can merge; duplicate writable definitions
are refused until state binding is supplied. This stage does not rebind native
state or produce a second entry wrapper.

U's `ebpfos.cut.retain` additionally identifies required local bodies whose
image addresses lack native FUNC BTF. Extraction/assembly retains these bodies
instead of making them unresolved imports. An explicitly selected member still
comes from its authoritative unit. Matching retained definitions from several
entry caches share one ELF body without needing a separate helper unit. C++
uses LLVM's function comparator after mapping references into the destination
symbol/type space, and requires non-debug producer metadata to agree. Existing
source type, ABI and state checks still apply; conflicting bodies or callback
inventories refuse instead of choosing a cache. Comparison is conservative:
metadata identities that cannot be matched may still require an authoritative
helper unit. Each entry program gets one copy of its reachable shared member.
Unmarked outside bodies retain the existing import behavior,
and genuine indirect-member inventories still require typed lowering.

The C++ inventory reports `unit_root` and `component_entry`. A retained local
body needs no separate unit or native entry; a private member with its own unit
needs no entry either. `build-component.py` prepares only unit roots and asks
the entry compiler to emit only component exports selected by C++. This permits
a member without native FUNC BTF to stay a verifier-visible subprogram in its
exporter's program. Inventory/layout counts include these helpers separately
from the export/program count; they are not independent cohort admissions.
`test-retained-members.py --linker LINKER --splitter SPLITTER --work BUILD
--out RESULTS [--before OLD-LINKER]` checks the actual C++ cut, intact helper
body, module/cache paths, equivalent shared copies, stale-body refusals,
constant storage and authoritative precedence. `--duplicate-before OLD-LINKER`
records the former multiply-defined refusal; `--indirect-plugin PLUGIN` also
checks that differing real C++ callback inventories refuse. Add `--entry-plugins
DIRECTORY --state-plugin GLOBALS-PLUGIN --btf-versions BTF-TOOL` to run the real
entry/publication/compiler orchestration against an image without helper FUNC
BTF. These host controls make no publication/execution claim.
For context-free diagnostic fixtures, `LK_TEST_RETURNS=program-returns.tsv`
with `run-components-kvm.sh` optionally invokes each program using stock test-run
on four CPU affinities, checking the tab-separated program/expected-result rows.
The guest needs test-run support. This does not publish L1 entries or measure
per-call cost; ordinary admission-only behavior is unchanged without the table.

State binding can run inside unit assembly before duplicate-definition checks:

```sh
EBPFOS_NATIVE_ADDRESSES=native-addresses.tsv EBPFOS_ROUTE_BTF=matching-vmlinux \
  .build/lk-component-linker/link --manifest manifest.json --component component_id \
  --units prepared-units.tsv --unit-pass-plugin route_globals.so \
  --unit-passes ebpfos-native-globals,verify --out component.bc --graph calls.tsv
```

`--unit-pass-plugin` can be repeated; `--unit-passes` uses LLVM's standard pass
pipeline parser. The pipeline runs on each selected in-memory unit after removing
copied function bodies and stale entry inventories, before merging definitions.
Cached input files remain intact. Passes receive the normal compiler environment;
this option does not emit entries or provide a native authority grant itself.
I's C++ native-global pass turns matching live Linux data into typed `.ksyms`
declarations, allowing units to share the original object rather than copy it
into BPF maps. Unbound duplicate writable definitions still refuse. Outside
function imports retain the component/counting rules. Run state binding before
linking when the per-function recipe otherwise schedules it after linking.

Read-only aggregate initializers are compared using LLVM's constant mapper in
the destination's type and symbol space. Identical named structs from separately
parsed units can therefore coalesce, including GEP references to other constants.
Field layout, values, expression flags/indices and referenced symbol identities
must still match. Initializers remain ordinary LLVM IR for the standard linker
and backend; duplicate writable state is still refused, even with equal bytes.

Identified structs parsed from separate cached units have different LLVM type
identities. Before LLVM's normal type remapping, unit ABI comparison checks their
IR shapes, including nested fields, packing, array/vector dimensions and typed
storage attributes such as `byval`. Equivalent aggregate arguments can therefore
link; changed layouts, calling conventions, extension attributes and storage
alignment still refuse. This is an IR ABI comparison, not recovery of pointee
contracts from opaque pointers or a replacement for BTF/type-version matching.

Resolved component calls also compare their actual LLVM calling ABI with the
import declaration: sign/zero extension, register and compiler-owned argument
storage attributes, including storage alignment. BTF type/version matching does
not replace that comparison. When the native cut removed the declaration, LK
recreates it from the call's ABI attributes without copying native purity
promises. Named imports use the same comparison. This retains typed pending L1
calls; it does not emit argument marshalling or permit native rebinding.

For modules with resolved component imports, native purity promises are removed
from ordinary function declarations/definitions and their call sites. A stale
`memory(none)` on a call between members otherwise lets LLVM discard that call
even after its callee gains a pending L1 import. LLVM intrinsics keep their fixed
effects; modules with only native imports keep the original optimization facts.
This also discards inferred `returned` parameter attributes on functions and
call sites before downstream optimization. They describe the old native body,
not the manifest's same-signature replacement contract. Otherwise LLVM can
keep an effectful import call but substitute its argument for its result.
The subprogram finalizer reuses named parameters from producer debug intrinsics
and records before synthesizing missing names; duplicate parameter metadata
previously crashed normal DWARF code generation. Full BTF types remain intact.
Return packing also records its generated result pointer with a whole-value
SSA debug description. After dead-argument elimination, the finalizer uses
those descriptions to renumber private parameters and retain their producer
types. Return packing applies the same correction before adding a parameter
when elimination already ran. Missing, fragmented or conflicting descriptions
remain unresolved; public entry contracts are not inferred or changed.
`test-parameter-debug.py --linker LINKER --indirect-plugin I-PLUGIN
--abi-plugin ABI-PLUGIN --abi-debug-plugin DEBUG-PLUGIN --work BUILD --out
RESULTS` runs actual packing/O2/finalization and checks binary BTF through
libbpf, intrinsic/record equivalence, unchanged executable bytes and negative
controls. Optional paired `--before-abi` and `--before-finalizer` reproduce the
old invalid BTF and demonstrate why both producer and late correction matter.
`test-import-returned.py --linker LINKER --splitter U-SPLITTER --btf-versions
BTF-TOOL --work BUILD --out RESULTS [--before OLD-LINKER]` checks actual host
replacement results, native-only and native-cut controls, unchanged caches,
BTF prototypes, both debug representations and repeatable objects. Its late
fixture-provider link is an in-program oracle, not installed L1 linking.
Replaceable result summaries also discard `nonnull`, alignment and
dereferenceable attributes on functions and call sites. Clearing `nonnull`
alone is insufficient: `dereferenceable` implies it again in the native
address space. Neither fact follows from BTF layout versions. LLVM can retain
all provider calls yet fold the caller's NULL check to the old result.
`test-import-nonnull.py` accepts the same tool/work/output arguments, with an
optional `--before` linker from d3d7c33a. Real native-cut and leaf-only
attribute inference controls check nullable replacements and unchanged native
behavior. Its KVM artifacts preserve pointer-return BTF; global pointer
returns still reject, and an import boundary cannot be retried as static.
ABI attributes, component contracts and counted-native inventories are preserved.
The linker also discards native `noalias` return summaries on functions and
call sites when a component import resolves. BTF does not promise fresh
allocation storage: a same-signature replacement can return an argument, so
the caller must observe writes through that result. Native-only modules keep
their original summaries. `test-import-noalias.py` accepts the same
tool/work/output arguments, with an optional `--before` control. It checks
actual source/U-cut replacement results, native allocator behavior, BTF
prototypes and unchanged caches. Its provider link is a diagnostic only.
Caller-context retries also inspect incoming calls' component contracts;
LLVM linking can replace declaration metadata with a provider definition.
A supplied `.text` body does not turn that import into a private member.
The ordinary wrapper can retry as static, while the imported pointer-return
boundary stays global and faces the stock verifier's rejection.

P's resumable-loop or source-caller lowering may remove a source member's ordinary-call ABI and
retain its implementation only behind its compiled entry. Its C++ producer marks
the entry with `ebpfos.component.entry-only` and its private helper with
`ebpfos.component.implementation` (version 1 and source symbol). LK consumes these
records, folds that private helper with LLVM's ordinary inliner, and accepts the
entry in place of the missing standalone body. Original global/static members
remain non-inlined. This also works after prior LLVM inlining. Such a member must
be an export; an ordinary intra-component caller is refused because it cannot
propagate a yield. `entries.tsv` reports `entry_context` rather than counting it
as an independently verified global source subprogram. L1 retains the invocation
arguments/lease and publishes only the final result. Host tests of this handoff
do not establish stock-verifier admission or kernel re-entry execution.

`layout.tsv` also reports these folded source members as `inlined_entry`, whether
their placement is in the program root or in its reachable typed helper. Each
reachable program contributes one source copy; this does not invent a source
BTF FUNC or independently verified global. `test-resumable-units.py` checks
whole-module, assembled-unit and previously inlined inputs against the producer.
The retained P caller-oracle image recognizes only `ebpfos_function_entry` for
typed publication: uniquely named helpers from unit assembly stock-verify there
but do not execute correctly through publication. See the measured handoff in
[LK status](../../../experiments/lk-component-linker/STATUS.md); object contract
checks alone do not establish that the runtime selected the typed export.

The linker now emits `ebpfos.component.typed_entry` as a BTF declaration tag
on each global typed helper, independently of its assembled ELF name. Existing
debug annotations are preserved; private pointer/context helpers receive no
marker. Binary object validation requires this marker for namespaced direct
typed exports. L1 kernel `26081f95a` resolves it from loaded FUNC records and
retains the existing global-verification/native-prototype/JIT checks, refusing
ambiguity, parameter/root markers and static candidates. The original producer
name remains compatible. This closes the measured publication gap on the new
diagnostic image; older images still need the original-name path.

Compiled-object checking also compares each represented cross-component source
import's actual binary BTF with its resolved contract: function prototype and
interface layout versions must agree. Matching manifest/exporter records alone
cannot authorize a stale caller declaration (`foo(int)` versus `foo(long)`) or
a changed pointee layout hidden behind an unchanged entry ABI. The check uses
libbpf's BTF model and leaves the ELF unchanged. `component_imports` in the
object-check report counts those represented imports; absent source imports
are not counted. Lowered L1 thunks will need their own emitted binding records;
this does not establish runtime binding or native-transition accounting.

Both `ebpfos.route.entry` and `ebpfos.route.context.entry` records are consumed;
their corresponding named inventories are rebuilt from surviving definitions.
Context entries retain their actual types and sections. Apply R's normal C++
lowering once to the linked module, preserving all emitted entry names and the
selected global members and `ebpfos_slot_license` through internalization. Validate native entries with
R's C++ entry-ABI pass. A valid linked module/ELF is a host diagnostic, not stock
verifier admission or L1 publication.

I's `ebpfos-route-publish-entry` pass emits a tracing admission root alongside
each native typed export. Run it on each function unit before linking. LK keeps
the `ebpfos.route.admission` root and its `ebpfos.route.entry` export together,
namespaces them separately, and updates both their contract references and BTF
debug names. `--compiled-entries` then selects the root as the program entry;
the ordinary typed export remains a global `.text` subprogram with its native
signature. For pointer-context entries, the publisher's pointer-returning helper
and source member retain static linkage and caller-context verification; LK
does not make those functions global again. No source body is inlined by this
policy. Surviving `.maps` definitions regain `llvm.used` retention so downstream
internalization preserves the global linkage required for BTF map definitions.
Duplicate writable map definitions still refuse; multiple pointer entries need
distinct compiler-owned result maps.
Source members still use the selected global/static policy. Internal members'
unused roots and typed wrappers are excluded. Existing context and unpublished
typed-entry units retain their previous selection behavior.

`--entries-out` names the selected program root for published native units.
`--entry-pairs-out pairs.tsv` additionally writes `symbol,entry,typed_entry,entry_mode` for
these admission/export pairs, so a loader can select the typed function in the
loaded program's BTF. Refresh pre-link report names from this C++ output; their
original `ebpfos_program` / `ebpfos_function_entry` names no longer identify the
linked functions. Preserve ordinary global typed exports through later
internalization; pointer-context helpers remain private. The pair
table is a compiler mapping, not evidence of verifier admission or publication.

Unit merging retains compiler-emitted license metadata while coalescing duplicate
constants; otherwise GlobalDCE removed the unreferenced GPL marker. For compiled
entries, it also retains parameter names on the cloned debug subprograms without
changing their signature or executable instructions. The stock kernel rejected
the previous anonymous BTF arguments, and libbpf silently dropped optional BTF.
The new KVM control requires actual kernel function BTF before reporting globals.
It compiles U/R/I output, loads one two-entry object and calls it through S's
existing L1 slot device; it is a scalar fixture, not BusyBox substitution.
See [LK results](../../../experiments/lk-component-linker/STATUS.md).

`--compiled-entries` preserves every emitted entry whose source symbol is a
manifest export, and refuses exports without an entry definition. It replaces
explicit `--entry` and scalar fixture selection. Internal members need no
independent entry; their unused generated entries are excluded. Entry bodies,
types, calling conventions and sections are preserved; this stage does not
generate a second wrapper or lower the native ABI. Extraction also removes
`ebpfos.route.entries` records for definitions it discarded, including in
library mode, fixing the observed stale entry advertisements. `--entries-out`
writes `symbol,entry,policy` TSV; policy describes the source member's
global/static choice (or `entry_context` for a resumable entry-only member), while
the entry itself stays global.

The current M3 inventory marks every member as an export in all 1,605
components. The linker honors that inventory and therefore does not claim
selective entry/program-count reduction on it. A refined entry/export set is
needed to keep shared internal members entry-free. S's L1 C context/status
entry and the compiler's native-signature lowering remain distinct: preserving
native typed entry IR does not establish a loadable program or a checked
context/return transport. These native signatures still need R's lowering to
the verifier-checked program ABI before publication.

Resolution refuses ambiguous owners, missing/ambiguous BTF prototypes and
unequal or unknown interface/shared read-write type versions. M3 supplies
the BTF-derived signatures and versions; this stage compares their records,
not BTF IDs or regex matches of native source/IR. Missing component owners
are reported as native candidates requiring U's counted binding.

Import binding uses explicit exports, separately from member ownership. A
private copy in another component does not make a sole export ambiguous;
overlapping members still appear in the ownership/census diagnostics. A member
with no export is refused rather than treated as an unowned native candidate.
Two actual exporters remain ambiguous, and the selected exporter must pass the
existing BTF/type-version comparisons. In selected-package mode its symbol must
also appear in `entries.tsv`; an interface for a private copied body does not
create a callable program. Dependency order and replacement importers follow
the resolved exports.

Add `--image-btf matching-vmlinux` (or its raw binary BTF) to check otherwise
resolved bindings against the supplied loading image. The linker uses M3's
`BtfModel` and libbpf's C API directly: symbol/prototype including integer
encoding, callable interface layout versions and shared read/write layout
versions must agree. A stale image produces a refused binding, which stops IR
linking if that import is used. Numeric BTF IDs are not compared across images.
`image_binding_check` reports accepted/refused checks; this does not inspect
the final program's ELF BTF, load it, or establish verifier admission. Without
this option the original manifest-only diagnostic is preserved.

The report retains schema `ebpfos-component-link-plan-1`, including full-graph
dependency-first SCCs and `stubs_first` for cyclic groups. SCC scheduling
describes load, bind, then publish; writing the plan does not load stubs or
establish runtime cycle safety. `replacement_importers` is a reverse dependency
inventory retained for consumers; replacement rebinds the exporter's L1 handle
under epochs rather than reloading that list of importers.

For IR linking, used outside imports with refused contracts stop extraction.
Resolved imports remain typed declarations, with `ebpfos.component.import`
metadata on both the declaration and direct call sites. Its single string is
the binding record JSON (importer/exporter/symbol, BTF prototype, interface and
shared type versions). `ebpfos.component.id` records the selected component;
`ebpfos.component.load` carries the SCC schedule JSON. The L1 entry compiler
must consume the contract before native lowering/BPF codegen. The graph labels
these edges `component_entry_pending`; the linker's native-address path skips
them and stub generation refuses them. Native-only imports remain available
to counted U lowering. No cross-component callee body is copied or substitute
return value emitted. L1 entry emission/publication is not implemented here.

For U's already-cut units, run component extraction **before** I's typed
dispatch and private ABI packing, supplying `--native-addresses` and image BTF
(or the legacy `--native-btf-functions` list). The cut represents direct calls as constant native
addresses with `ebpfos.indirect.targets` symbol/signature records. C++ resolution
now consumes those call sites even when their source declaration has no uses:
resolved single-target `direct-native` calls become typed pending component
calls, after the recorded address matches the supplied symbol table and the
LLVM call/declaration ABIs agree. Missing declarations are recreated with the
actual call type; no body or ABI adapter is synthesized. Refused contracts stop
linking at these sites too. Dynamic/multiple-target component inventories need
typed indirect L1 lowering and are refused at this stage.

Resolved calls lose their native dispatch inventory, and pending declarations
lose `.ksyms`; otherwise I or libbpf could send them to the native function
instead of the replaceable export. Native-only inventories stay intact and
counted. Pending component calls still require the L1 entry compiler: a scalar
diagnostic emitted as BPF is refused by stock libbpf open for its unresolved
component extern, rather than accepted as a native kfunc. This is a host parsing
control, not verifier admission.

One component object holds one program per entry. A global member is verified
once **per loaded program**, against its BTF signature. Libbpf places one copy
of each reachable member in each entry's program, regardless of the number of
call sites. `--layout layout.tsv` reports those entry closures for direct calls;
unresolved indirect calls still need I's dispatch lowering. ELF body counts do
not establish loaded duplication. The KVM probe records actual kernel function
info and JIT sizes. `archive/experiments/lk-component-linker/report.py` compares measured
per-entry copies with a shared extension export and chooses the faster option
for that measured member; other members remain unmeasured.

`--stub-imports symbols.txt` emits a typed global placeholder instead of the
listed import's body. It supports integer or void return types, retains the
source BTF signature, and reports `compiled_import_stub` call edges. A stub is
not a fallback implementation; bind all placeholders before publishing an
entry. Stub generation supports initial target loading, but cannot make stock
freplace accept extension-to-extension calls or implement dynamic cycles.

With `--native-addresses`, C++ reads native function availability directly from
`--image-btf` using its libbpf model. A supplied `--native-btf-functions` list
still takes precedence for legacy callers. This is availability, not native
kfunc authority: exact outside calls get U/I's one-target native-import metadata. The existing dispatch
pass must lower these to counted native transitions. Missing native BTF remains
an unresolved import; no replacement value or uncounted boundary is generated.

`--component-imports mapping.tsv` maps an outside source symbol to a generated
typed L1 bridge symbol, preserving its BTF signature in `.ksyms`. The member
body is absent from importers. This mapping runs before native lowering and
removes original-body purity assumptions across replaceable dispatch. Members
cannot simultaneously be imports; indirect/address-taken uses are refused.
This explicit mapping is retained for historical host fixtures. Its Python
bridge producers were removed in `bf36c005`; product linking uses manifest
contracts and the compiler's L1 entry path instead.

The diagnostic `loader.c` loads a selected export as a stock extension and binds it to one or
more compatible import stubs. Manifest binding is a separate diagnostic;
the C API compares the actual source and target BTF
function types and the kernel verifies the extension. This matters because
stock freplace accepts some scalar-width conversions that this component
contract refuses. Structural pointer contracts require manifest layout-version
checking; the loader accepts nominal struct pointers and rejects unsupported
signature kinds. The API deliberately makes no graph/epoch-publication claim.

Stock freplace cannot extend another extension and does not provide link-update
for this link type. An export's extension entry can be shared by multiple
importers; a whole multi-export component is not thereby callable as one shared
loaded program. Multiple exports mean multiple entry programs, with measured
per-entry duplication. Arbitrary multi-level dynamic graphs and cycles remain
unsupported by stock freplace. L1 admission also rejects an extended program
(`ebpfos_check_program`, `is_extended`); attaching first and then publishing a
fresh importer therefore requires package-wide extension leases. The current
loader does not implement those leases or epoch publication. The design now
specifies the handle-bound L1 entry for general cross-component calls.
The historical multi-entry/package KVM measurements are in LK's report.
Ftrace redirection is now diagnostic only; new product execution must use
the L1 direct entry and C++ compilation path.

Host diagnostics: `sh tools/componentizer/component_link/test-link.sh` and
`python3 tools/componentizer/component_link/test-plan.py --linker .build/lk-component-linker/link`.
For binary-BTF controls, build `tools/ownership/build-btf-tools.sh BUILD-DIR`,
then run `python3 tools/componentizer/component_link/test-image.py --linker
.build/lk-component-linker/link --btf-versions BUILD-DIR/btf-versions`.
Entry integration controls use the actual C++ plugin:
`python3 tools/componentizer/component_link/test-entries.py --linker
.build/lk-component-linker/link --entry-plugin .build/i-indirect/route_entry.so`.
Selected-package controls: `python3 tools/componentizer/component_link/test-packages.py
--linker .build/lk-component-linker/link --btf-versions BUILD-DIR/btf-versions`.
Native-cut controls: `python3 tools/componentizer/component_link/test-cut-imports.py
--linker LINKER --splitter U-SPLITTER --indirect-plugin I-PLUGIN
--btf-versions BUILD-DIR/btf-versions`. Optional `--baseline-linker` reproduces
the preceding linker defect; `--out` retains diagnostic IR/logs.
Import ABI controls: `python3 tools/componentizer/component_link/test-import-abi.py
--linker LINKER --splitter U-SPLITTER --btf-versions BUILD-DIR/btf-versions --out RESULTS`.
These use actual Clang signed-char and by-value aggregate calls and refuse
changed extension/storage alignment on both named and native-cut imports.
Unit assembly controls: `python3 tools/componentizer/component_link/test-units.py
--linker LINKER --splitter U-SPLITTER --entry-plugin R-ENTRY-PLUGIN --out RESULTS`.
These exercise the actual C++ producers, LLVM/BPF ELF member sharing, global/static
policy, ABI preservation, context metadata and state/identity/ABI refusals.

Before merging cached units, C++ also compares retained source type layouts on
duplicate function declarations/definitions. Opaque LLVM pointers alone allowed
a caller to write one layout while its authoritative member read another: a
same-size field reorder produced 100 instead of the source result 7. Complete
debug pointees, including recursive records and array dimensions, now detect
that conflict before LLVM remapping. Typedef aliases and file/line identities
are ignored. Missing records and forward declarations supply no complete-layout
evidence; actual BTF contracts and stock verification remain required. This
changes neither member bodies nor the global/static verification policy.
`test-unit-pointees.py --linker LINKER --out RESULTS [--before OLD-LINKER]`
reproduces the wrong native host result and checks refusals, matching layouts,
typedef aliases, input-order stability and unchanged cached inputs. Its host
differentials do not establish KVM execution or a BusyBox running gain.

Actual slot-emitter control: `python3 tools/componentizer/component_link/test-slots.py
--linker LINKER --splitter U-SPLITTER --plugins I-PLUGINS --build BUILD --out RESULTS`.
KVM: `sh archive/experiments/lk-component-linker/run-slots-kvm.sh S-DIRECT-SLOT-IMAGE RESULTS`.
The runner never builds or changes that kernel image. Exporter epochs reload the
same compiler artifact: admission/program identities are single-use. Native slot
callers retain their handle. Cross-component contract-call emission is still open.
