# Calls through source fields

Private IR helpers whose callback bodies have no recoverable native prototype
can inline at ordinary direct calls before callback specialization when their
actual callback inputs have complete value flows. Unknown inputs retain the
helper dependency. Helpers with assembly remain direct dependencies in both
the record and missing-prototype inlining routes.
A lazy definition must have its actual IR body available before inlining. Their
actual instructions and guards supply the behavior; no replacement prototype
is invented. Cleanup removes switch cases outside a complete finite flow of
literal integer/pointer constants through casts, selects and acyclic PHIs.
Unknown, poison, frozen and cyclic flows retain their cases. Open callback
inputs remain indirect. The report counts `private_callback_helpers_inlined`
and `literal_callback_cases_removed`; this optimization supplies no memory
or callback permission.

The C++ analysis in `../static_calls/indirect_calls.h` shares the source BTF,
prototype and value-flow support of the static-call plugin. Build it with
`sh tools/componentizer/static_calls/build.sh OUTPUT.so`.

`ebpfos-indirect-discovery` records every non-assembly indirect LLVM call in
`EBPFOS_INDIRECT_OUT`, using `EBPFOS_STATIC_CALL_BTF` for source BTF. Fields
are nominal record/member pairs, including nested initializer leaves. Stores,
atomic assignments and direct callback arguments retain their source values.
The report checks each candidate's BTF prototype and call ABI separately from
body availability and completeness. Discovery preserves the module.

Unmapped writes (including integer representations), memory intrinsics and
opaque direct/indirect call effects may change callback storage;
until their alias/span effects are resolved, nominal field sets remain open.
Unknown parameters, encoded addresses and incomplete registration effects
also remain open. No set becomes closed merely because its observed members
are finite. These obligations apply to tracepoint probe storage as well.

Complete MC streams distinguish translation-state changes from source writes:
control-register assignments and INVLPG retain opaque CPU reads without
assigning callback storage. INVPCID additionally retains its actual 16-byte
descriptor read. Neighboring stores, changed address registers, unsupported
instructions and fault/alternative paths keep their ordinary effects. Source
calls, attributes and ordering remain unchanged; this supplies no machine
operation admission or permission to encode CPU-observed callable values.

When template expansion proves that no operand is referenced, a complete MC
stream with no memory effects can still have backend loads or output spills
from indirect constraints. The analysis retains each such operand's full
`elementtype` width, including register/memory alternatives. Only native
data spans exclude callback writes; callback slots remain unknown writers.
Missing widths, operand references, implicit machine memory and overruns
stay unresolved. This changes effect attribution, preserving the call and
its ordering attributes.

A fixed local data object can be passed to a private writing helper when its
complete address uses stay within the actual remaining object extent and its
stored scalar values derive only from that object's scalar reads or constants.
Constant offsets, native views and callback overlays are checked together.
Captures, unknown calls, variable offsets, pointer transport and implicit
argument copies remain unsupported. This classifies source effects; it adds
no pointer authority or bounds to generated code.

PKRU read/write instructions have register effects, not callback-memory writes
([Intel 2B](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2b-manual.pdf),
[Intel 2D](https://cdrdv2-public.intel.com/789589/334569-sdm-vol-2d.pdf)).
Older assembler forms emit their opcode bytes. The effect reader decodes the
complete emitted object and accepts a literal executable body only when it is
one architectural register instruction. Mixed bodies, padding, incomplete
instructions, calls and memory accesses remain unresolved. Source instructions,
ordering attributes and subsequent uses of changed registers are preserved;
this summary does not lower an instruction or grant pointer authority.

A retained containing source record can identify unknown callback writes
outside a pointer's native child. Each parent must dominate the write,
contain that exact native child at the declared offset and cover the entire
write interval. An ambiguous parent or any parent overrun keeps the effect
global. The actual native callback fields and their copy dependencies retain
the unknown value; no pointee type, target or generated-code bound is added.

Acyclic PHI/select/freeze input graphs retain each incoming path separately.
A native declaration must dominate that path's incoming edge or the final
access. Intermediate merge declarations and final-access declarations remain
additional storage views; flattening them could lose callback overlays.
Repeated incoming SSA values still require a proof on each path. Every
containing extent and callback overlay is preserved. NULL inputs, missing
views and overruns remain unresolved; recursive merges keep the ordinary
conservative seed/leaf walk. These facts identify source effects and add no
pointer type or bound to generated code.

Complete duplicate native record graphs retain every initializer, store and
uncertain writer as possible source producers. Matching checks the entire
native storage graph, including names, offsets, bounds, pointees, qualifiers,
tags and callback signatures; a matching layout or prototype alone is
insufficient. Field identities and call prototypes remain separate. The
runtime binding's writer/source-field dependencies include these alternatives;
no pointer or write authority is inferred. Callable contracts use the same
complete nominal graph comparison for duplicate record IDs. Every nested
field, offset, bound, callback prototype, qualifier and annotation must match;
return and argument paths are checked separately. This supplies compatibility
only: unknown producers and memory effects still prevent a closed dispatch.

Callback field copies are source-effect dependencies between nominal BTF
record/member pairs. Initializers and stores seed their function/NULL sets;
a worklist propagates those sets and unresolved inputs to a fixed point,
including cycles. Partial callback loads or stores remain unresolved.
This removes recursive-load uncertainty for supported copies while retaining
all unresolved alias, write and registration effects.

Aggregate producers visit the complete source and destination storage domains,
including containing declarations, merged addresses and private actual inputs.
Slot positions are relative to the access: another occurrence of the same
nominal field at a different byte position must also be covered. Copies require
one compatible native source slot at every destination slot and refuse union
code overlays. A complete zero clear contributes NULL to every overlapping
native callback prototype, including union alternatives. It can also clear
complete eight-byte erased code transport without assigning it a prototype.
Partial, nonzero, unknown and overrunning spans retain their ordinary unknown
effects; producers are published only after the whole domain succeeds.

For a copy from a known global object, the source summary includes only that
object's initializer and stores that can reach it. Private caller arguments
retain the source/destination pairing; an unresolved destination contributes
to every matching object. Array instances within an object remain combined.
Missing object initializers stay unresolved. Calls use the whole nominal
field target set, including calls through mixed value flows. Object summaries
and the actual copy origins are reported in `object_effects` and source rows.
Prototype mismatches propagate through copy dependencies as unresolved inputs.

Private helpers with no address-taking have exactly their direct IR callers.
Their callback parameters collect those actual arguments, including forwarding
through other private helpers. Defined return values use the actual arguments
at each call; constant conditions choose the corresponding value. Exported
or address-taken helper inputs remain open. [Source-effect discovery](../../../experiments/sc-static-calls/SOURCE-EFFECTS.md)
now closes 23 canonical sites, including 19 private parameter calls.

Immutable callback arrays supplied to a typed pointer-to-callback parameter
retain every initializer target. The native formal supplies the element
prototype even when an optimized automatic array has no BTF VAR; conflicting
contracts stay unresolved. A specialized reader keeps its indexed loads and
comparisons, uses the ordinary table dispatch, and is published with the
array's initializer owner. Mutable, nullable or incompatible arrays are not
specialized; unsupported code-address observers prevent table encoding.

Callback-argument reports record the physical IR argument and its original
BTF source argument separately, plus the source callback prototype and each
known target's BTF compatibility. Reduced signatures use debug parameter
mappings from the defining function; inlined helpers' debug parameters cannot
rename the surrounding function's arguments. Missing or ambiguous source
mappings are not guessed. An IR ABI verdict is only reported for an actual
call site; fields and callback producers without such a call use NULL for
that diagnostic. These records still do not constitute a closed effect ledger.

Compiler controls:

```sh
python3 tools/componentizer/indirect_calls/test.py --plugin OUTPUT.so \
  --out results/sc-indirect-controls
```

The synthetic fixture has two compatible ops methods, a closed store and
stack initializer, a singleton field, NULL storage with a source guard and
an unrelated field with the same prototype. Separate fixtures check an
unresolved stored parameter, erased pointer/integer stores, address observation,
and opaque direct/indirect call effects, including a masked-store intrinsic.
None creates a false closed set.

[Canonical discovery](../../../experiments/sc-static-calls/INDIRECT.md).

`ebpfos-indirect-lower` lowers closed, compatible calls to a direct target
for a singleton, or an LLVM switch whose cases call every target directly.
Singleton calls preserve the original storage representation and its readers.
A typed GEP through a record array retains the following constant member;
variable byte or scalar offsets remain unresolved.
Read-only callback pointer arrays use their BTF VAR/element prototype. LLVM
constant globals qualify; private globals also qualify when LLVM's global-use
analysis finds no stores or address escape. Every initializer is checked
against that prototype. Encoding requires every reader to use a supported
call, private callback parameter or equality comparison; an address observer
keeps the source representation. The typed global binding registry retains
the initializer owner, target code and readers for republication together.
Scalar callback globals with a definitive initializer and native BTF prototype
also retain known producers when their address escapes. Their writer set stays
open. Complete eight-byte writes at the exact slot belong to that global;
partial writes and unknown addresses keep their wider effects. The global
binding registry includes ordinary and atomic writer functions. Known targets
on an open global do not permit dispatch or pointer encoding.
The source arguments, return value, calling convention and call attributes
are preserved. Dispatch helpers have real debug/BTF parameters; they are
ordinary compiled subprograms whose entire target closure needs stock
admission. Their generated selector argument currently limits multi-target
calls to four source arguments. Varargs, musttail/invoke, operand bundles and aggregate ABIs
remain unsupported.

Unlowered calls retain `ebpfos.unresolved.call` metadata describing their
source field and unresolved effects. Final BPF subprogram preparation reports
any remaining register-indirect call instead of emitting `callx`, which the
stock verifier rejects. Direct calls and LLVM's immediate helper-number
representation remain available; the stock verifier checks their contracts.
The lowering report lists `unresolved_calls` with known targets and reasons.

Function values used by a lowered field become scalar entry identities in
the same pointer-sized storage. Initializer leaves and closed stores are
rewritten; full-width pointer-to-integer stores are recognized as exact
representations too, without accepting integer arithmetic or partial writes.
Source pointer slots must be 64 bits. The load and existing source NULL guards remain. Equality with a
known function is rewritten to equality with that identity. A field is only
rewritten if every reader is a handled call or equality test: address
observations, escapes and unsupported merges prevent a partial rewrite.
Unattributed reads and opaque call read effects prevent field encoding too.
Atomic field updates are recorded by discovery but not encoded yet. Closed
SSA PHI/select function values are encoded locally without changing their
other uses. No function address relocation is needed by the dispatch.

Reads through compatible pointer alternatives retain every actual source
field. A closed call dispatches over their target union, while each field
keeps its own prototype and producers. All fields feeding the load must use
the same identity encoding; an unsupported producer or reader on one field
blocks the entire merged representation. Each field's binding entry records
the shared reader and dispatcher, so publication covers changes to either
target set. Nominal identities and unresolved source effects are unchanged.

A selected field's copy sources must use the same entry representation.
The compiler includes those source fields, including cyclic dependencies,
and encodes the group only if every producer and reader is supported.
Copies preserve their original load/store positions and synchronization.
The field registry additionally records source record/member dependencies;
changing a source target set requires republishing the dependent copy
writers, dispatches and readers together.

Closed private callback parameter channels use the same scalar identities.
Every producer argument, private forwarding parameter, field store and reader
must use a supported representation. Unsupported address observations,
escapes, pointer ABI attributes and forwarding block the whole channel.
The compiler adds `__ebpfos_parameter_binding_table` and
`ebpfos.parameter.bindings`, recording reader function/argument, BTF prototype,
target identities and producer functions. These dependencies retain which
producer components must be published together with a changed target set.
Return effects are discovered; return-value representation lowering remains
unsupported.

For this linked source image, distinct function symbols have distinct scalar
identities; a collision is a compiler error. The source's function equality
and NULL equality are preserved. Closed initializer/store flows ensure each
defined source call selects exactly the same function. The switch default
is unreachable because a call of NULL or a value outside the closed set is
undefined in the source; it is not a native fallback or an admission check.
Unknown writes/values are rejected by completeness analysis before this
rewrite. Whole-program write attribution and source pointer idiom proofs
remain necessary; the canonical open fields are not encoded.

The compiler adds `__ebpfos_field_binding_table` in `.ebpfos.bindings.fields`,
alongside the static-call registry. Each typed row names BTF record/member,
FUNC_PROTO, closed/encoded flags, an array of identity/compiled-function
pairs, source store-writing functions, initializer objects, reader functions
and generated dispatch functions. The matching
`ebpfos.field.bindings` metadata supplies these dependencies to component
assembly. Publishing a new writer/initializer with another target requires
republishing its field dispatch and the components containing its readers.
`EBPFOS_FIELD_BINDINGS_OUT` records those typed publication dependencies as
structured JSON for reports. The compiled
runtime must maintain entry identities and object/view ownership across
versions and serialize publication at the design's drained epoch; this pass
does not implement or test that protocol.

M2 and product closure extraction read the retained call binding metadata,
including the whole target set. The dispatch itself is an executable body,
so its verification cannot be omitted as if it were a source binding node.
[Measurement](../../../experiments/sc-static-calls/INDIRECT-MEASUREMENT.md).
[KVM closure test](../../../experiments/sc-static-calls/OPS-CLOSURE-TEST.md).

Native x86-64 Linux SysV varargs intrinsics use their complete source descriptor
extent (two 32-bit offsets and two pointers); `va_end` has no addressable effect.
`va_start` and `va_copy` check that extent against every native storage view,
retaining callback overlays, copy reads, unknown addresses and overruns. Other
ABIs remain unresolved. This summarizes source effects and preserves the
intrinsics and attributes; it does not lower varargs or grant pointer bounds.
The footprint follows [LLVM 18's X86 lowering](https://github.com/llvm/llvm-project/blob/release/18.x/llvm/lib/Target/X86/X86ISelLowering.cpp).

Duplicate native storage graphs remain ambiguous for call discovery. Their
retained SSA declarations can still constrain memory effects: every matching
native record and every applicable ordinary declaration must exclude code
over the complete access span. Code uses without an identified native field
protect the whole ambiguous source address unless every applicable native
view identifies the same complete eight-byte transport interval. Then each
alternative field retains its code bits; no alternative selects a call field.
Crossing, partial, missing or undominated views still protect the whole address.
Bounds, callback overlays and
declaration dominance remain required; no field, prototype or callee is
selected from these effect views, and no pointer authority is supplied.

Optimized `dbg.value` records with exactly `DW_OP_deref` also describe a local
allocation's complete contents. They use the same native type and allocation
checks as `dbg.declare`; ordinary pointer values, fragments, adjusted addresses,
width mismatches and contradictory records cannot supply that storage identity.
Code bits and callback fields remain protected.

Fixed stack records can also describe memory effects when their complete field
layout matches BTF but pointer members' pointee graphs differ. Pointer tags,
qualifiers, nominal pointee names and code/data distinctions remain checked;
every matching storage alternative constrains the span. Exact code slots and
unknown callback writes retain those alternatives. Call discovery still
requires the complete source graph and actual BTF prototype.

Private helpers receiving a fixed local callback record are inlined only when
its identified callback stores have complete actual value flows and match
their slots' BTF prototypes. A formal callback type alone does not close its
values. Constant callback specialization also follows typed stores into local
records, preserving actual pointers. After substitution, record consumers are
revisited with fresh source analysis; a caller/helper pair is expanded once
across those rounds. LLVM store forwarding, scalar promotion and constant
control folding expose the supplied callbacks; only affected callers receive
that cleanup. The original interfaces and open inputs remain available, and
captures or writing callees keep their memory effects. This is ordinary source
optimization, with no pointer permission or loop-bound change. Calls carrying
operand bundles, optnone bodies and helpers with separate field-write contracts
remain unchanged. The publication report counts `local_record_helpers_inlined`.

When a write overlaps callbacks, every matching native field retains its
unknown stored value. The analysis scopes the write only after all storage
views cover its complete span; full zero clears contribute NULL to all
covered native callback fields. Private actual inputs, intermediate merges
and the original per-CPU pointer's views remain constraints. An overrun,
missing declaration or erased source keeps the write globally unresolved.

Private fixed allocations retain their data-only effect classification through
variable GEPs when the source integer range holds at address formation and every
use, including its access width, stays within the complete allocation. Unit
increment loops also use unsigned strict endpoint guards when all initial values
are below the endpoint. Captures, code bits, negative offsets, inclusive overruns
and unknown ranges remain unresolved. These facts classify source effects;
they neither alter Linux instructions nor supply generated pointer authority.

Fixed scalar KOperations retain the instruction lifter's existing memory
footprint metadata. Discovery checks that complete span against the actual
storage views instead of decoding emitted BPF proof bytes as x86. Data-only
spans introduce no callback effect; overlapping callbacks retain unknown
writers on every affected field. Missing/malformed footprints, additional
pointer arguments, operand bundles, unknown addresses and overruns remain
opaque. Known function-address operands still mark erased code storage.
Neither metadata path changes instructions, memory attributes or pointer
permissions; an absent footprint never implies a memory-free operation.

Argument-free KOperations can retain a complete read-only source effect.
Frame/return-address lowering supplies that fact before image call discovery;
discovery retains opaque reads and excludes callback writes. The snapshot,
raw-bit result and conservative memory clobber stay intact. Missing or
malformed tags, extra arguments and operand bundles remain unresolved.

Declared native entries can retain a read-only addressable-memory fact from
their complete source bodies and decoded assembly. This removes their opaque
callback-storage write effect while retaining opaque reads, LLVM ordering and
the original call. Stores, unknown callees/assembly, temporary-stack writes,
indirect assembly outputs and mismatched signatures refuse the fact. Opaque
reads still prevent encoding observed callback values; the fact grants no
pointer permission or target and registers no additional native entry.

Instruction fact readers inspect only metadata attached to the instruction.
Absent function-ID, memory or read-only tags do not register new LLVM metadata
kinds, even when unrelated source tags are present. Discovery preserves those
module bytes as well as the instruction effects.

The original-symbol per-CPU producer's immediate `this_cpu_ptr` call selects
an instance; it does not read or write callback fields. Discovery and WK's
call inventory recognize that same helper form. Source object recovery checks
the actual source BTF VAR, per-CPU storage membership and complete physical
layout; descriptor-image metadata IDs are not source-image type IDs. Field
accesses through the selected pointer retain their normal span and callback
producer checks. This changes neither the helper invocation nor its verifier
contract, LLVM memory attributes or pointer permissions.
Before exposing a template, the producer retains its actual initializer as a
compiler source effect. Referenced symbols keep their LLVM address-taking and
liveness through `llvm.compiler.used`; erased code bits remain code storage.
Discovery checks the source layout and consumes those original values.
Unavailable initializers retain unknown records. A storage declaration cannot
be encoded as an initialized object; singleton calls can still bind directly.

Decoded GS accesses also keep that original storage domain after exposure.
The retained initializer, canonical per-CPU VAR and complete layout must agree;
the whole accessed byte span still excludes callback and erased-code overlays.
A full-width pointer load follows its actual BTF slot through the same domain
check. Scalar loads, missing source facts, overruns and mixed domains supply no
pointer type or closed target set. The original instructions stay unchanged.

Area operations retain the original variable and local byte offset as a source
effect. Discovery checks that variable's canonical per-CPU layout and its
execution-image area member against the actual destination footprint before
projecting the write back to source fields. The loading table still uses the
area root and original operands. Missing or inconsistent mappings retain
unknown effects; callback overlaps and erased code values remain code storage.

Ordinary accesses through a selected per-CPU area retain source effects too.
A constant byte projection must fit one original variable in the execution
image's area layout; its VAR, symbol metadata, canonical per-CPU membership,
physical layout and complete access span must agree. Every overlapping area
member and applicable native view is checked. Data spans exclude callback
writes; code spans retain unresolved field writes. Missing variables, shifted
mappings, crossing spans and erased code remain unknown. This recovers an
effect domain without retyping the selected pointer or changing instructions.

A non-power-of-two native record stride can wrap onto another member, so
unknown wide indices still supply no field identity. Discovery can exclude
callback writes only when the complete physical/native record and every
applicable source/parent view contain data, and the complete access fits an
alignment cell of gcd(stride, 2^64). Callback overlays and actual code
transport protect the whole record. Native callable parameters, loads and
returns remain code through SSA and integer encoding, including decoded
assembly outputs with displacements. This is a storage-effect classification;
source addresses, allocation bounds and generated instructions are unchanged.
[Scoped core evidence](../../../experiments/sc-static-calls/RECORD-DOMAIN-EFFECTS-20261011.md).

A validated enclosing record on a pointer merge constrains the selected write.
Carry that view only while checking its exact native inputs;
it does not describe other uses of those pointers. Every incoming overlay,
smaller parent and complete byte span still constrains the effect. The native
child's extent is a subobject extent when all selected source parents cover
the access. Unknown inputs and erased code remain unresolved; this changes
neither pointer types nor call identities.
[Scoped scheduler evidence](../../../experiments/sc-static-calls/SELECTED-CONTAINERS-20261011.md).

Integer reconstruction can erase a nominal pointer type while retaining its
native source declarations. A preceding, independently validated child view
can anchor an exact container for effects only. The selected write checks
every incoming child declaration at its actual PHI edge, every additional
source view and every callback overlay; absent/late anchors and incomplete
spans refuse. Neither the container nor the child becomes a pointer type or
call-field identity.
[Scoped source-merge evidence](../../../experiments/sc-static-calls/SOURCE-MERGE-EFFECTS-20261011.md).

A pointer load through a finite SSA selection of native field offsets retains
the common BTF pointee type only when every complete pointer field agrees.
Scalar, unaligned, unknown, out-of-record and differently typed alternatives
refuse. A frozen offset is followed only when its operand is proved defined:
freezing a possibly poison selection can produce an arbitrary integer instead
of one of its arms. This supports seeded tree backedges without selecting one source
field or its callback producers; call target sets still follow all stores
and registrations, and erased code and containing overlays remain checked.


Binding registry dependency schema 2 uses identity/source-prototype pairs for
reader, writer, producer, parameter-owner and dispatcher references.
`__ebpfos_source_function_references` supplies their identity, source prototype
and symbol name; `ebpfos.source.function.references` retains the IR association.
These are source dependencies, with zero prototype explicitly unresolved.
They supply no callable value or memory permission. Target schema 2 uses the
same symbolic identity/prototype representation in target descriptions;
publication resolves these references to checked exports. Actual source
callable values, target metadata and direct call operands remain unchanged.
The versioned registry entry types end in `.v3`; the target descriptors alone
establish neither a closed set nor an admitted or loaded function.


The ordinary `ebpfos-indirect-lower` pass also attempts checked L1 imports
following closed-set lowering. It uses the existing source BTF, execution-image
BTF and native definition environment. Images without checked entries skip this
step without creating debug metadata. Each attempted rewrite still needs its
matching image prototype and normal kfunc argument/result checks; a request
file supplies no runtime registration. See the [scheduler pipeline check](../../../experiments/sc-static-calls/SCHEDULER-PIPELINE-20261015.md).


The source compiler can emit provider requests before a matching provider exists.
Run `ebpfos-checked-indirect-requests` with `EBPFOS_STATIC_CALL_BTF` naming the
source BTF and `EBPFOS_CHECKED_REQUESTS_OUT` naming a per-compilation JSON file.
The ordinary `ebpfos-indirect-lower` pipeline also emits that file when the
output variable is set, before looking for registered checked entries. Leave
it unset to retain the existing path. Run source planning before native ABI
rewrites when preparing a provider from the original source module.

Requests use the status ABI (`checked_status: true`) and the same source-site,
prototype and physical-call checks as the consumer. They leave source IR
unchanged. P consumes the JSON through `checkedExports` in the original native
unit and publishes the resulting matching image/definition. Requests do not
register a symbol or bypass normal import, memory or verifier obligations.
See the [complete scheduler class check](../../../experiments/sc-static-calls/SCHEDULER-REQUEST-PIPELINE-20261015.md).

`checked_provider_inventory.cpp` reads `REQUESTS_JSON SOURCE_BTF NATIVE_DEF IMAGE_ELF`
and reports all requested entries without compiling source or emitting bindings.
It retains equivalent complete-source prototype candidates and independently
checks registration, image FUNC presence and executable symbol presence.
`present_abi_unchecked` requires the ordinary importer and verifier afterward.
Run `test_checked_provider_inventory.py --help` for the seven real-image metadata
controls. The [complete provider gap table](../../../experiments/sc-static-calls/PROVIDER-GAPS-20261016.md)
ranks source users separately from WK barrier and closure counts.

`checkedExports` adds `prototype_mismatch` to an existing source-prototype
refusal. It reports the innermost failed BTF/debug comparison (type, kind,
name and size), without changing compatibility or export decisions. See the
[complete124-reference comparison](../../../experiments/sc-static-calls/REFERENCE-PROVIDER-LAYOUT-20261016.md).

Explicit pointer-sized C callback unions retain each complete source prototype.
The planner requests every distinct member; the consumer requires every typed
status entry and tries the next only on a pre-invocation prototype mismatch.
Successful zero/error results exit immediately. Independent conflicting views,
unknown members and retained CFI bundles refuse. See the [whole signature-conflict
group check](../../../experiments/sc-static-calls/UNION-CALL-TYPES-20261016.md);
provider requests grant neither registration nor verifier admission.

The prototype-refusal diagnostic also lists missing/extra named record members
and changed offsets; this changes no compatibility decision. `checked_type_census`
uses the request's `checked_status` namespace (omitted/false retains legacy).
`test_checked_type_census.py --help` checks both modes on a borrowed status-only
image. [Complete scheduler table and124-reference check](../../../experiments/sc-static-calls/REMOVED-ROUTE-TYPES-20261016.md).


For calls whose C type disappears before linked IR, `capture_callsite_types.cpp`
preserves the declared callee expression type in a diagnostic Clang unit:
`--rewrite PREPROCESSED_I CLANG_AST_JSON SOURCE_ROOT DEBUG_PREFIX OUTPUT_I MANIFEST`.
The AST must describe the same preprocessed input (a root object or array of
filtered roots). Compile OUTPUT_I with full standalone debug types, then run
`--resolve CAPTURE_BC SOURCE_BTF MANIFEST TYPES_JSON`. Only debug types are read;
no captured body is imported. Use the original configured source/headers/Clang
flags. Complete recursive BTF matching refuses absent or conflicting types.

Set `EBPFOS_CHECKED_CALLSITE_TYPES=TYPES_JSON` for planning and lowering. Multiple
unit manifests can be combined by concatenating `calls` only when their
`source_btf_sha256` agrees. Original DIFile MD5, source file/function/line/column,
physical ABI and all independent retained type facts must agree. These facts
supply an expected prototype only: target membership, native prototype checks,
argument contracts, failure paths and normal verification remain mandatory.
`test_checked_callsite_types.cpp SOURCE_IR SOURCE_BTF FUNCTIONS` checks the whole
selected group and restored checksum/location/type/CFI mutations with that env.


The checked-call ABI also models x86-64 Linux SysV value records with two exact
64-bit integer/pointer fields. Both fields must fit the native register bank
without SysV rolling the whole record back to memory. The full C record stays
in the target witness; the public kfunc interface keeps each pointer field in
its own typed argument. Padding, bitfields, declaration contracts and other
ABIs refuse. `test_checked_source_abi.cpp` checks layouts and refusals;
`test_checked_register_records.py` extends the existing class PoC through real
Clang record ABIs and complete host result/store comparisons. These diagnostics
provide no kernel admission credit. [Whole residual group and P/WK handoff](../../../experiments/sc-static-calls/SOURCE-RECORD-EXPANSION-20261016.md).


Source callback cloning/helper inlining and constant-argument specialization
preserve interfaces in `EBPFOS_NATIVE_SET`, including aliases, while native
imports are deferred. The original direct call remains for the ordinary image
prototype/argument checks. This creates no native entry or permission; a missing
ABI adapter still refuses. [Complete19 scheduler-helper group](../../../experiments/sc-static-calls/NATIVE-CALL-BOUNDARIES-20261016.md).

`native_function_catalog.cpp` accepts `--native-btf NATIVE_BTF` after optional
`--extend`, before its ordinary arguments. Callable membership then checks the
actual native definitions against that descriptor; requested dispatch/reference
exports still use `SOURCE_BTF`. The boundary definition's restrictions, full
ABI/type/effect checks and monotonic extension checks remain mandatory. Omitting
the option preserves the prior single-descriptor behavior. P must replay using
the current image's coherent native IR/BTF, then publish/boot that image before
WK/RT can use its added members. The function-level `bpf_kfunc` declaration tag
only advertises registration; argument/type/context tags still refuse, and
boundary flags plus L1's plain-call guard retain acquire/release constraints.

The request's `destructive_dispatch: true` selects privileged catalog eligibility
and typed `KF_DESTRUCTIVE` entries together; `checked_status: true` is required.
`--destructive-dispatch` selects the same mode explicitly. Either spelling also
supports `--upgrade-status` for all original status providers in a boundary list.
Extension requests contain new entries only; replaying an existing export still
refuses its symbol collision. A matching L1 guard/classifier and real registration
remain necessary before any generated entry can execute.


`native_set/refresh_internal_unit.cpp CURRENT_IR UPDATED_UNIT ROOTS_FILE OUTPUT_IR`
refreshes a rebuilt trusted native C unit before native optimization. It reuses
the original private state and initcall assembly, checks ABI/source types and
state ownership, and rejects unchecked new pointer imports or mutable storage.
Rebuild the final image's DWARF/BTF and registry afterward. The fourteen actual
unit controls are `native_set/test_refresh_internal_unit.py`;
`test_checked_image_types.cpp` compares prior registration graphs across BTF
renumbering. `test_checked_registration*.cpp` exercise only a catalogued no-op
type witness, target refusals and the ordinary capability load check.


Function-reference imports also validate the original native FUNC against the
current source function’s physical ABI, complete BTF type graph and contract
parameter names. An integer-returning getter alone cannot establish its target
prototype. A mismatch leaves the original operand unchanged and records a reason.
`test_checked_reference_imports.cpp SOURCE_IR SOURCE_BTF NATIVE_ELF DEF OUTPUT_JSON
MODE` checks every published getter; MODE is `baseline`, `arity`, `contract` or
`layout`. These host diagnostics execute no original function bodies.

Only ordinary address data is rewritten; assembly immediates, operand bundles
and call targets retain their own contracts. `test_checked_lower_shapes.cpp
SOURCE_BTF reference-boundaries [OUTPUT_BC]` checks discovery and replacement;
the optional bitcode isolates the assembler constraint for a backend check.
