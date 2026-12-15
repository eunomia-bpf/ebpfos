# Compiled component linking

`link.cpp` resolves imports only to compiled component exports by symbol,
BTF signature and layout versions. Missing or ambiguous exports and mismatched
versions are refused. Dependency cycles form publication groups; there is
no native fallback, native entry or route binding.

Build: `build.sh OUTPUT_LINKER [OUTPUT_SUBPROGRAM_PLUGIN]`.

`link-units SOURCE.bc NATIVE_ELF --entry-image LINKED_AOT_ELF --components`
keeps the original native DWARF, source copies and private calling conventions
while discovering physical publication sites in the linked AOT image. Omitting
`--entry-image` retains the same-image runtime path. Actual reserved or ftrace
sites do not override compiler-private ABI or noinstr placement; the existing
component planner attaches those bodies to their holders. This selection occurs
after compilation and supplies no replacement/rollback evidence by itself.

The proposed returning warning mode runs after packing and before object
emission. From the repository root, select the owners of the returning,
no-message once warnings in the matching image.

```sh
python3 -m tools.componentizer.component_link.warning_sites IMAGE OWNER [OWNER ...] > SITES_TSV
native-component --warning-sites INPUT_BC SITES_TSV OUTPUT_BC
```

The [site reader](warning_sites.py) emits candidate ordinals and complete
inline locations. Index zero is the first record at `__start___bug_table`. Count
all records before filtering. Both instruction bytes must lie in
`[_stext, _etext)` and the empty format string must begin in
`[__start_rodata, __end_rodata)`. This excludes discarded initialization
code without closing gaps in the table. The index is local to that image and must
be regenerated after relinking. The packager emits a constant `u32` argument to
`void bpf_ebpfos_warn_once(u32 site)` and retains the original continuation.
It refuses ambiguous records and unsupported warning forms. Only the
resident kernel can authorize a site. Without the resident function the
load fails. Ordinary packaging remains unchanged.

Before BPF emission, `ebpfos-component-elf` expresses a strong 32/64-bit
cmpxchg success used only by branches as equality between the returned old
value and the expected operand. It runs after scalar cleanup to avoid BPF's
intermediate Boolean materialization. The original atomic operation, memory
ordering, volatility, alignment and metadata remain. Weak operations and
non-branch consumers stay unchanged. Nonconstant expected operands are frozen
once and shared by the atomic and its branch, so an undef-capable value cannot
choose different bits at the two uses. Literal undef/poison operands stay
unchanged for the existing source audit. `ebpfos-strong-atomic-branches` exposes
the same rule for scoped comparisons. [Paired live-switch evidence](../../../experiments/rt-live/atomic-branch-analysis.md).

`export-abi INPUT.bc OUTPUT.bc` gives selected externally visible LLVM `fastcc`
definitions a C export that directly calls the unchanged internal implementation
with its original calling convention. Ordinary C definitions remain unchanged;
other public conventions refuse. Run it before ordinary lowering. It preserves
source formal types and annotations in the new export's argument descriptions,
so the existing memory-contract pass can check its complete forwarding graph.
It introduces no nonnull/trusted annotation or optimizer assumption. The
compiled-import check still requires matching LLVM ABI and logical source types.
For a linked component, `export-abi INPUT.bc OUTPUT.bc --inline-entry MEMBERS`
uses a generated member list, emits one C body per selected entry and updates
its existing direct callers at compile time. Selected exports also lose hidden
visibility so libbpf retains independent global verification. LLVM inlines the original body
into that export and removes the private copy; this adds no runtime adapter.
Unsupported conventions still refuse. `component.py --c-export TOOL` runs this
before publication contracts, retaining the compiler's checked loop gates.

[Allocator KVM evidence](../../../archive/experiments/rt-component-runtime/pcpu-analysis.md)
includes the missing-argument-description rejection and its repair.

`runtime_contract.cpp` serializes the existing libbpf-backed BTF model's
symbol, canonical callable prototype and interface type-version dictionary
as structural layout data for `runtime/link/compiled/link.c`. Its CLI is
`runtime-contract BTF SYMBOL CONTRACT.bin REPORT.json [--btf-name NAME] [--storage-type TYPE]...`; words use little
endian order. This is publication-time compatibility data, not verifier
evidence or a signature. The complete loader still needs code references,
callee argument/context contracts and every accessed layout outside the
callable interface. The [compiled policy measurement](../../../archive/experiments/rt-component-runtime/link-analysis.md)
keeps those obligations separate from the admitted metadata scan.
The optional BTF name pairs a logical symbol with its actual compiler-emitted
function record. Explicit exported storage types can also enter the
layout dictionary, so reusing a global map requires its actual BTF layout
version even when that type is absent from the callable prototype. Equivalent
named declarations from several linked C units yield one version; missing or
conflicting layouts refuse. These names do not discover complete owners,
aliases or users. [Loaded runtime handover/CSVs](../../../archive/experiments/rt-component-runtime/entry-set-runtime-analysis.md)
exercise the actual shared metadata and allocator storage contracts. `loaded_exports.cpp` inspects resident program function
records and BTF for bootstrap/diagnostics, distinguishing callable global
subprograms from context roots and private helpers. [KVM loading evidence](../../../archive/experiments/rt-component-runtime/loaded-analysis.md)
does not establish independently loaded cross-object calls or code retirement.

For BPF components, a defined non-entry function whose address is used stays
static: stock function-address loads require `BTF_FUNC_STATIC`. This applies
when joining separately compiled units that made their own roots global for
independent admission. Explicit entries and manifest-declared exports remain
global, as do ordinary direct callees and native-target compilations. Retention tables and casted direct
calls do not count as address uses. The original body and source write
metadata remain; the verifier checks actual caller/callback contexts.
This supplies neither a storable code-pointer capability nor a native callback
argument contract. [Scheduler checks and next failures](../../../archive/experiments/sch-file-link/callback-linkage-20261017/analysis.md),
`test_function_address_linkage.py`.

`build-elf.sh OUTPUT_DIRECTORY` builds the final BPF ELF preparation plugin
and publication linker. After lowering, `ebpfos-component-elf` makes callable
BTF names agree with ELF symbols while preserving types, annotations and
debug scopes. On BPF targets it removes the native unwind-table attribute,
whose `.eh_frame` section the standard BPF linker cannot relocate.
For used external record globals lacking a debug variable, the pass now emits
an external BTF variable from the retained complete source declaration. The
record's by-value integer/array layout must match the IR; absent or unsupported
descriptions remain unbound. Clang's `-fno-eliminate-unused-debug-types` retains
these declarations when compiling component providers. Storage stays in its
single actual definition. Standard libbpf linking checks the imported record;
an equal-size declaration with reordered members refuses. The
[runtime handover differential](../../../archive/experiments/rt-component-runtime/handover-analysis.md)
records the missing-variable failure, actual shared-state execution and the
matching/reordered shared-data controls.
`elf-link OUTPUT.o INPUT.o INPUT.o ...` matches every external function to
one compiled global definition using this project's canonical BTF prototype
and interface type versions, then calls libbpf's ordinary ELF linker. The
result contains the callee bodies and direct BPF calls; all closures still
require verifier admission. This is a static bootstrap publication image,
not calls between independently allocated JIT programs. Changed callees
require republishing affected callers. [KVM direct-call evidence](../../../archive/experiments/rt-component-runtime/direct-analysis.md)
records unresolved, duplicate and layout-drift refusals separately from
actual source execution. After-handoff compiled linking remains open.
For IR assembly use `--units functions.tsv --members MEMBERS --out OUTPUT.bc
--graph CALLS.tsv`, or `--input INPUT.bc` with the same member selection.
`--static-members` keeps selected helpers in caller context. `--entry` names
component boundaries for placement; it creates no native caller adapter.
Image bitcode reading materializes only selected function bodies by default;
prototypes, metadata and referenced storage remain intact. `--lazy-input=false`
retains the eager reader for comparison. Text IR and `--units` remain supported.
The subprogram plugin also exposes `ebpfos-inline-stack-borrows`. After source
write-contract analysis and internalization, it uses LLVM's ordinary inliner
for nonrecursive private constructors that store a typed argument subobject
pointer into a declared argument field, when the caller supplies actual stack
storage for the destination. The borrowed argument may differ from the
destination argument; both identities must match the source field declaration.
The complete source body stays in the allocating frame, where stock BPF can
check the actual borrowed-pointer spill. This grants no pointer lifetime or ownership.
Surviving inlined source attribution and loaded containing-function BTF must
be reported; no separate JIT function is claimed for an inlined constructor.

Finalizing compiled subprograms also inlines a bound writable-memory helper
when its actual argument comes from typed kernel storage. A writable byte
interface cannot discard that object's BTF field identity. Ordinary LLVM
inlining keeps the complete helper at the call site, where each store still
requires the caller's exact source write declaration and the verifier's type,
bounds and lifetime checks. Existing field/range/global/bitfield declarations
stay attached to cloned writes; no permission or pointer fact is synthesized.
After checked input composition, retained pointee descriptions on loaded,
returned or merged pointers can also select the real helper. Complete ordinary
C pointees identify the default memory interface when no explicit extent is
retained; explicit parameter/type/function contracts and invalid/zero extents
keep their calls. This selection establishes no verifier pointer fact.
The helper's export and address uses remain. Recursive, weak/interposable,
unknown, variadic, optnone and incompatible calls keep their existing boundary.
Nominal typed writer interfaces and ordinary stack/byte-buffer callers stay
on their existing calls. The rule runs both in the product component linker
and in normal subprogram finalization, including already compiled units.
It adds no loop state or runtime check; per-call timing requires execution.

The plugin also exposes `ebpfos-inline-register-results`. It removes bound,
direct aggregate-return calls with ordinary LLVM inlining, before
WK extracts individual bodies or after component internalization. Callers and
callees must use the same source-target LLVM ABI. Ordinary calls, including
unresolved or indirect calls, remain unchanged and need their own compiled
bindings and verification. Local helpers and strong `dso_local` definitions
qualify; a public definition and its exported prototype remain intact.
Preemptable/weak definitions, cycles among aggregate helpers, escaping
interfaces, variadic or `optnone` functions and musttail calls are excluded.
A helper's `noinline` size/stack hint does not supply a callable BPF
aggregate ABI; the resulting containing body still faces the stock stack and
instruction limits. Complete bodies, debug scopes and existing field/range/global
write declarations stay on cloned operations. No result buffer or permission is
introduced. An inlined helper is admitted only through its containing function;
its standalone aggregate export remains unsupported. The generic argument-ABI
control and focused printk checks are reported in
[the type-rule table](../../../experiments/v-verifier/WHOLE-IMAGE.md).

The late `ebpfos-abi-debug` pass also lowers scalar signed/unsigned
multiply-with-overflow intrinsics of widths 1–64 on BPF. It preserves the
modular product and overflow flag using scalar arithmetic; larger products
use 32-bit limbs for the high word. This avoids backend-generated wide
libcalls after IR lowering. Native targets, vectors and wider intrinsics
remain unchanged; no callable prototype or verifier limit changes.

`--data-symbols SYMBOLS.tsv` optionally resolves linker-declared data aliases:
one initialized IR definition must have the exact same nonzero linker address
and LLVM storage type/address space as the required declaration. Ambiguous or
incompatible storage fails. The address is used only to establish equality;
the output refers to the compiled data definition, never native storage.

For contracts use `--manifest MANIFEST.json[.gz] --plan-out PLAN.json`.
`--component ID` selects that component's members. `--image-btf` optionally
checks source-image BTF layouts; it never resolves runtime addresses.

Retained host tests cover compiled calls, per-unit ABI and pointee drift,
constant/state conflicts, scope placement, private helper BTF, contract types
and publication groups. They establish no KVM admission or execution.
The old cached native-round replay adapter is removed; it depended on the
retired `runtime/unified_cohort.py`. Current regressions build compiled
providers directly with this C++ linker.
Historical native substitution reports are in
[history](../../../archive/history/toolchain-before-end-state/component_link/README.md).

For the maintainer's [current native-set stage](../../../docs/native-set.md),
`elf-link` retains external BTF functions declared in `.ksyms` for libbpf's
kernel-symbol resolution and the kernel's registered kfunc contracts. Ordinary
component imports still require one compatible compiled definition. A kernel
import cannot also bind to a compiled definition. This adds no native address
lookup or fallback; registration and prototype checking remain with L1/libbpf.
The ABI pass must preserve kfunc pointer returns (`f24fac1f7`). The
[focused KVM differential](../../../archive/experiments/rt-component-runtime/kfunc-analysis.md)
uses the selected Linux min/max component and stock numeric iterator kfuncs;
it does not measure the native-set hubs or WK's expanded dependent population.

`compiled-imports CALLER.bc OUTPUT.bc PROVIDER.bc ...` prepares imports after
provider lowering and before ELF emission. It checks the original source
prototype retained in `ebpfos.source.value-abi` (or the ordinary source debug
type), argument record completeness, register ABI and target data layout.
Matching imports receive the provider's physical BPF debug prototype with the
actual ELF symbol. Checked private-packet forwarding restores the original SSA
arguments; ordinary LLVM SROA and dead-code cleanup then remove obsolete private
packet storage from the affected callers, before final field analysis and ELF
emission. Source values and caller/provider contract checks stay intact. Duplicate
providers and source differences refuse; `.ksyms` declarations retain the
kernel prototype. This does not supply verification or code ownership.
Ordinary Fast-to-C imports also reuse the existing
[narrow-input extension proof](../../../docs/idioms/scalar-entry-extension.md).
Only the declaration's unnecessary input promise is removed after source and
callsite checks; the provider's normalization and the actual caller's stronger
extension attributes and values stay intact. Results and other ABI attributes
retain their exact checks.
`--link` performs the ordinary LLVM only-needed join after those checks.
Compiler-generated ODR readers with `ebpfos.checked.read`, no escaped address
and a distinct debug definition receive an input-local symbol before joining.
Separately lowered readers can have different physical argument lists; they
must keep their actual bodies rather than silently share one definition.
LLVM/BTF linkage, source argument descriptions, annotations and instructions
stay intact. The same join preserves input-local implementations identified by
`compiler_functions.h`: explicitly marked compiler functions and retained
CPU/storage forwarders from their synthetic debug unit. Public imports and
escaped addresses retain their symbols; duplicate private identities that
cannot be separated refuse rather than silently reuse another input's body.
Other functions retain ordinary linking and the existing call-ABI audit. The component runner uses this combined checked join; the default mode
still prepares declarations for callers that perform their own LLVM link.
The [scheduler reader join](../../../archive/experiments/sch-file-link/private-readers-20261016/analysis.md)
retains real mismatched inputs and the subsequent verifier refusal.
For constant-specialized source functions, the C export retains
`ebpfos.native.constant-formals`. A Fast-to-C import may use that record only
when both sides describe the same complete original signature and the same
mapping of every original formal to a uniquely used physical argument or an
equal scalar/null constant. All physical formals must be covered. The C export
establishes the public convention; its private `DW_CC_nocall` description can
then be normalized while retaining every source type. Missing or different
projections, escaped function values, argument attributes, musttail calls and
operand bundles retain their refusals. No argument value or memory permission
is changed. The [scheduler intake](../../../archive/experiments/sch-file-link/admitted-intake-20261016/analysis.md)
retains the actual I/O completion callers and negative controls.
`build-elf.sh` also builds this tool. The
[BusyBox accounting differential](../../../archive/experiments/rt-component-runtime/vm-analysis.md)
records the real memory-extent/source-record mismatch, strict header checks,
typed ELF binding and eight compiled publications.

`context_object.cpp INPUT.bc OUTPUT.bc [--scalar-computations] EXPORT...`
places source members in caller context while retaining checked readers and
public memory-free scalar functions as independent globals. The optional flag
uses the existing scalar-calculation outliner, with its all-input contracts.
After ordinary optimization, pointer selects become branches/PHIs that retain
the actual alternatives; no pointer bits are selected with integer masks.
[Timer-group KVM evidence](../../../archive/experiments/rt-component-runtime/hrtimer-group-analysis.md)
records real loop/provenance/log-capacity failures, paired replacement results
and unchanged preceding fair component executable sections.

`version-object INPUT.bc OUTPUT.bc PREFIX --share-data` namespaces function
versions while retaining original data definitions and data aliases. The
loader must retain their actual storage across compatible code replacement;
function aliases still follow their code version. Default namespace behavior
and `--inline-internal` remain available.
`--constant-argument=FUNCTION:INDEX:VALUE` substitutes an explicit scalar argument
assumption in that source body, retaining its entry signature. The ordinary LLVM
optimizer performs folding; no guard or wrapper is generated. This is a producer
assumption, not a static proof of its scope. The publisher must ensure every call
obeys it and restore the generic version before the assumption changes. Normal
verifier and link admission still apply. See the UC1 experiment for the controlled
workload and its verified/trusted distinction.

`--constant-field=FUNCTION:ARGUMENT:BYTE_OFFSET:GLOBAL` substitutes uses of a
scoped pointer-field load with the original global address. A comma-separated
offset path follows pointer loads, and the value may name a function. This
can freeze an unchanged method inside a rebound operations table without
assuming that the table pointer itself equals the original table. This is a recorded
producer assumption, not an inferred invariant or admission rule. Original
loads remain for LLVM to optimize, preserving volatile/atomic source effects.
`--inline-chain=ROOT` (repeatable) keeps those entry ABIs while internalizing
other definitions in the prepared private chain for ordinary LLVM inlining.
Source attributes, including explicit noinline, remain; LLVM uses its existing cost model.
The separate --inline-internal option retains its existing alwaysinline behavior.
Supply the actual callee definitions and operations-table initializer. The
publisher still owns assumption validity, scope binding and retirement; no
validation, runtime guard or wrapper is generated.

`runtime-contract ... --storage-section SECTION` adds actual ELF section
layout to the existing publication contract. `--storage-section all` selects
writable `.data`/`.bss` sections and their named subsections. libbpf fills actual
section extents and VAR offsets before hashing field names, offsets, extents
and complete BTF types. Unknown/missing extents refuse. Equal total size alone
cannot establish compatible global storage; initial values are not layout
identity and may change while retained storage keeps its current values.

[Scheduler placement KVM evidence](../../../archive/experiments/rt-component-runtime/placement-group-analysis.md)
reproduces eight settings resets with fresh per-version global maps. Retaining
all four writable allocations, original data names and their section contracts
matches separate native/eBPF switching and rollback. `test_shared_data.py`
checks LLVM namespaces, actual ELF/BTF section contracts, same-size field-order/
signedness differences, compatible initializer changes and refusals on the host;
it supplies no verifier or live-reference proof.

`image_link.cpp INPUT.bc SOURCE_BTF TARGET_BTF OUTPUT.bc` binds retained typed
IR to a rebuilt execution image before ELF emission. Existing instruction
symbols/prototypes select target descriptor IDs. Per-CPU addresses resolve to
the original allocation member name plus its relative displacement; both images
must retain that member's C storage layout, pointer qualifications and declaration
contracts. There is no uniform-offset assumption. Constant address operands,
existing descriptor payloads, matching BTF IDs and the native CPU template's
external debug extent are updated together. LLVM constant-expression users of
the CPU root are first materialized as instructions, including nested integer
expressions and PHI predecessor uses, then face the same coordinate and access
checks. Initializer escapes and whole-root escapes still refuse. Source guards
and control flow remain. Dynamic whole-area arithmetic, escapes, incompatible
storage and inconsistent source metadata refuse before output is opened.
Native kfunc records also retain matching original symbols and prototypes.
This is a compiler image relocation, not admission or real-entry activation.
Already-selected CPU bases retain their common allocation through pointer
PHIs and selects, including grounded loop merges; the original control flow
and pointer checks remain. See the [allocation rule and scheduler checks](../../../docs/idioms/per-cpu-pointers.md).
When the complete per-CPU storage graph and its variable contracts are equal,
unclassified dynamic addresses and descriptor operands derived from the original
template keep their source expressions. This supplies no index bound. Changed
layouts still require symbolic coordinates; inconsistent constant-coordinate
markers still refuse. Extracted inputs that omit the named instruction bindings
must first restore them against their source image with
`ebpfos-koperation-bindings`, before image relocation and ordinary target-image
lowering. A descriptor through a pointer loaded from a native per-CPU-qualified
field retains its object-relative displacement when both complete storage graphs
and contracts match. It is not rebased as a whole-area coordinate. Unknown origins,
changed storage and out-of-pointee spans refuse. The [complete scheduler writer
class](../../../archive/experiments/u-imports/scheduler-writer-class-20261016/analysis.md)
retains the corresponding native-pointer control and complete source permissions.

Typed-symbol pointer producers also retain their descriptor row after their
source-object check. Older extracted units can omit a row for an already
emitted instruction. When the table exists, `image-link` resolves that use's
ID and descriptor name against the supplied **source** BTF, then performs the
same complete target-prototype, payload and byte-prefix checks. An explicit
contradictory row or an ordinary native function ID still refuses. This neither
emits a new operation nor establishes a pointer fact; the resulting program
still needs the normal verifier check. [Scheduler replay](../../../experiments/rt-live/descriptor-analysis.md).

Anonymous callback signatures can have several equal native BTF copies: a
table field, its named implementations and a generated dispatcher. Image/type
relocation binds an ambiguous callable through the same member of an already
identified complete named C record or union. All identified owner fields must
agree on the endpoint. Field layout, qualifiers, declaration tags and argument
contract names remain checked; ordinary argument labels may differ. Unidentified
or conflicting owners retain the refusal. This changes type references, not
Linux calls, bodies or write permissions. `test_callback_relocations.cpp` covers
source field identity and conflicting interfaces.

`field_relocate.cpp OLD_BTF NEW_BTF INPUT.tsv OUTPUT.tsv TYPES.csv` preserves
exact source write declarations across equal storage layouts. An optional
`--percpu-symbols` uses the same named-allocation coordinate resolution as the
IR linker; use it together with image-linked code. Without it, a changed CPU
area root still refuses. Shared wrapper types may outlive an unrelated removed
allocation; actual referenced globals must still bind individually through the
normal typed-global pass. Neither tool creates pointer, lifetime or caller-ABI
facts. Complete validation precedes opening output tables. Host controls are in
`test_image_link.cpp` and `test_field_relocate.cpp`; the complete scheduler
measurement is recorded in `archive/experiments/rt-live/`.

Build the standalone tools with LLVM 18, the matching kernel tool headers,
`-std=c++17 -fexceptions`, LLVM core/IRReader/BitWriter libraries and libbpf,
libelf, zlib and zstd. Shared LLVM plugins require shared/PIC libbpf instead of
the executable-only archive; see the existing
[PIC linkage lesson](../../../archive/lessons/pic-libbpf-shared-llvm-plugin.md).

`entry_abi.cpp LIBRARY.bc IMAGE_BTF MEMBERS REPORT.json` audits logical and
physical register contracts without changing IR. Unsupported packets, layouts
and excess used formals remain explicit refusals (exit 6). An unused address
already erased to a 64-bit word may retain an incomplete C record declaration:
the audit checks its nominal name/kind, pointer width and qualifiers without
requiring object offsets that the function never uses. Any executable use,
physical pointer formal, sized forward declaration or complete record keeps
the ordinary incoming-object layout check. `test_entry_unused_opaque.py` checks
these refusal boundaries against an actual retained source unit.
`entry_points.cpp
VMLINUX ABI_REPORT.json [COMPILED_ELF]` discovers existing mcount sites in live core text;
initialization text and absent sites refuse. Pure scalar-check metadata comes
from LLVM effects and the native prototype, not per-function configuration.
With `COMPILED_ELF`, the plan also compares the actual emitted global types
using L1's current native-entry shapes. This catches fixed-memory parameters
and scalarized pointer returns introduced after source ABI auditing. It is
not admission: L1 repeats its checks against the loaded program. Nineteen
controls compare this type plan with the actual kernel cold comparator.
`library_audit.cpp` reports `compiled_call_abi` when an internal call's physical
prototype or calling convention differs from its definition, even if opaque
pointer LLVM linking and verification succeeded. Closure selection reports
the affected callers rather than inserting an adapter.
`register_entry.cpp INPUT IMAGE MEMBERS OUTPUT REPORT` restores selected
scalar-tail roots to their matching native register signature before C export.
It uses the common checked packet descriptor, complete logical/native layouts,
typed pointer stores, ordinary LLVM inlining/SROA and original write ownership.
A compiler-private packet and its read helpers disappear; actual kernel-memory
read boundaries stay. Existing packed callers, excess native registers and
packets that cannot be eliminated remain explicit refusals. Emitted types and
L1 admission still have to pass independently. No runtime adapter is installed.
`component.py` automatically uses the `register-entry` sibling of `entry-abi`
when installed; `--register-entry` overrides the tool path globally. No
function-specific packet descriptions or configuration are needed.
The same tool restores compiler-private packets at checked native imports.
It checks the actual image prototype and retained source layout, and forwards
pointer slots only from their original SSA pointer (or literal NULL). The
common packet proof requires unique dominating stores and excludes aliases,
other readers, captures and ambiguous writes. A dominating store can precede
the call's NULL-guard block. Native types, call witnesses and `.ksyms` binding
remain; ordinary SROA removes the obsolete packet. No scalar address becomes
a pointer and no memory or lifetime permission is added. Native argument
contracts and verifier admission still apply to the restored direct call.
`build-entry.sh OUTPUT` builds the two read-only tools and this compiler tool. The complete scheduler
publication, real-caller observations and limitations are in
`experiments/rt-live/entry-analysis.md`.

The native register exporter and read-only ABI planner share `opaque_address.h`.
A complete restored body may use a nominally matching named forward-declaration
input only as a64-bit identity word: equality/inequality and representation-
preserving casts, with no dereference, escape, arithmetic, ordering or unknown
consumer. The physical debug type is an unsigned word; `source.value-abi`
retains the original pointer signature. LLVM removes the private packet before
normal stock verification. Export works on a draft module so refusals after
inlining leave the original body and ABI intact. No pointee extent, pointer
capability, trust or non-NULL fact is supplied. [Actual BusyBox entries and
negative controls](../../../experiments/rt-live/busybox-abi-analysis.md).


`call_argument_policy.cpp BASE POLICY ROOT BOUNDARY ARG OUTPUT REPORT NAME`
composes a pure, acyclic scalar policy at one checked native boundary. Its
optional `--or-mask=MASK` mode requires all return/select/PHI leaves to be
integer constants contained in MASK, and ORs the accepted payload into ARG.
Unrelated bits and all other call arguments stay unchanged. Dynamic or
out-of-mask payloads refuse; existing effect and undefined-operation checks
still apply. This compiler interface does not replace kernel verification or
prove a native boundary's semantic domain. [KVM database policy evidence](../../../experiments/rt-live/policy-conflict/analysis.md).
