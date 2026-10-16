# Linux static-call bindings

`pass.cpp` is an LLVM18 C++ plugin, built with `build.sh OUTPUT.so`.
`EBPFOS_STATIC_CALL_BTF` selects the saved matching-image BTF.

Discovery retains `unmaterialized_source_effects` when lazy definitions have
unread bodies. The available initializers and selected bodies still supply
candidate targets, but that partial scan cannot publish a closed binding.

Callback write discovery also consumes the existing complete per-CPU
store/arithmetic footprint. `EBPFOS_TYPE_BTF` identifies its execution-image
descriptors; source fields and bounded data spans still use the source BTF.
Only complete data spans exclude callback effects. Callback overlaps, erased
function values and missing or unsupported footprints retain unknown writes;
arithmetic retains possible old-word reads. This classifies source effects
without changing the call's instructions or ordering.

* `ebpfos-static-call-discovery` writes structured JSON to
  `EBPFOS_STATIC_CALL_OUT`, preserving the module.
* `ebpfos-static-call-lower` replaces trampoline calls and function values
  (including aggregate initializers and updater operands) with a
  function-typed bound entry. It emits `ebpfos.binding` function/call metadata,
  `ebpfos.bindings` module metadata and the constant IR registry
  `__ebpfos_binding_table` in `.ebpfos.bindings`. Each registry row contains
  entry, source key, source initial target, selected target, BTF FUNC_PROTO id,
  completeness flag, candidate array and count. The entry declaration carries
  its actual LLVM function prototype and BTF id. Candidate arrays include
  mismatches as unresolved dependencies; they do not permit those links.
  Entries, initial/selected targets and candidate arrays use source identity/prototype pairs, with names in
  `__ebpfos_static_function_references`, rather than function addresses in
  data. They follow trampoline-to-entry replacement and retain exactly the
  metadata target set. Publication resolves compatible verified exports;
  source keys keep their original values. Exact initial states remain in
  `ebpfos.binding.initial` metadata; a NULL state uses a zero identity with
  the binding prototype, and an unrepresentable state stays unresolved.
* `ebpfos-static-call-bind` consumes a JSON object at
  `EBPFOS_STATIC_CALL_SELECTION` mapping source key names to selected function
  names. It resolves the calls and registry's selected target before codegen,
  refusing incomplete sets, absent bodies and targets outside the set. An
  address-bearing entry gets a compiled direct-call body, preserving the
  binding's identity when two bindings select the same target. A subsequent
  compiler publication updates both that body and previously selected direct
  calls, retaining the entry's BTF contract and candidate dependencies.

M2's existing idiom census reads the binding metadata as candidate callee edges
and an unresolved indirect edge when incomplete. Product `whole_kernel/split`
retains every target body in closure extraction, including unselected targets.
The `ebpfos.static.calls` list makes the module-assembly pass exclude these
mutable entries from instruction lifting. No trampoline instructions are
read, synthesized, compiled or emulated.

The rewrite preserves call operands, calling convention, attributes, debug
location and instruction position. The original trampoline declaration is
Linux's `typeof` declaration; the compiler checks its IR ABI against the
recovered BTF prototype and each call. A permitted target additionally has
that BTF prototype, modulo qualifiers/typedefs, and the same IR prototype and
calling convention. The bound call is a deferred direct relocation, not an
indirect call or a runtime table lookup. At publication the selected compiled
function receives the same arguments. This is a local call-lowering argument;
stock admission of the entire linked closure remains required.

Open parameter/memory flows, unassociated updates and mismatched prototypes
cannot be selected. A void static-call NULL state has a typed compiled
return-only target; JSON `null` selects it only in a complete binding whose
verified candidate set contains it. Source key NULL values and unconditional
argument evaluation remain unchanged. Non-void NULL/RET0 bindings remain open
until their source return rules are represented. In particular, an int-returning
tracepoint iterator and a void-returning probe are not silently conflated.

Compiler-recorded protected CALLs retain their real callee and actual inputs.
Their target operand is a direct-call encoding, not formal zero or a data
escape; genuine address uses keep inputs open. Updates and registrations use
the same normalized arguments. Callee body writes stay in the ledger, while
missing bodies or malformed records keep the CALL opaque.

Private key-pointer slots retain their initializer and every ordinary store.
Key writes through a recognized CPU selector use the original template's
object identity only when the entire write fits its native storage extent.
This separates another object's stores from key producers; it does not fold
mutable CPU-instance values through the template initializer. CPU-selected
keys still retain function-cell producers, while crossing or unknown spans
remain open.
Module assembly or a writing inline assembly call keeps their destinations
open: a symbolic writer need not appear in the slot's LLVM use graph. The
registration-table analysis supplies the same cached assembly obligation
even when no source ELF was provided. This does not parse symbolic assembly
into guessed key producers or suppress its other memory effects.

Mutable private callback slots and arrays retain the same assembly obligation.
Their ordinary indexed storage still supplies known initializers, stores and
readers when its writer set is open; neither publication nor identity encoding
is allowed from that incomplete set. The MC memory-effect decoder excludes
proved non-writing streams from this obligation. Empty compiler barriers
retain their LLVM ordering attributes while emitting no hidden instruction.
After a complete source scan, the existing native span analysis also preserves
private storage closure when every assembly write is proved to stay in data
storage. Module assembly, unread bodies, unknown footprints and callable
overlaps keep the obligation. This refines effects without changing pointers
or granting write authority.

Private helper inputs also require a complete incoming caller set. Module
assembly and undecoded inline assembly keep that set open even when LLVM
records no address user. A separate MC proof preserves data-only streams;
assembler aliases are resolved while the parser context is alive, and unknown
symbols remain uncertain. The existing compiler-owned KOperation marker
identifies a compiled call edge; memory and pointer effects remain required.

Discovery follows typed field loads to source global initializers and pointer
stores, retaining the writer's location and value flow as well as candidates.
The field identity is the BTF source record and constant byte offset, rather
than a shared function prototype. A load from an explicit global excludes
stores to a different explicit global; an unknown source object includes all
matching objects and stores. Mutable storage remains unresolved: these are
dependencies to retain, not permission to select a target. Optimized helper
arguments with reduced arity use debug value mappings to source parameters.
Duplicate BTF FUNC records are usable only if their source prototypes agree.
An imported native declaration without a canonical FUNC can recover its
prototype from the registered interface's retained debug signature. Every
logical type must resolve in the source BTF graph and match the physical ABI;
native-image type numbers are not source-image type numbers. Ordinary missing
declarations and abbreviated record graphs remain unresolved.

Callable pointers and integer-encoded callable values retain their known
function producers through SSA selections. A freeze whose operand is not
proven defined retains `unbounded_frozen_pointer` or
`unbounded_frozen_integer`: poison can freeze to an address outside the
recorded producers. Key and object flows retain the same uncertainty; native
field identities and data-only storage spans cannot pass through such a
pointer freeze. Nested merges preserve the open set; defined source actuals
and LLVM's defined-operand proof keep finite alternatives.

Private helpers whose address is not taken collect callback values from all
their direct IR callers. Returned callback values are followed through a
defined source body using the actual arguments at that particular call;
constant conditions choose only their selected arm. Static-call updates and
tracepoint registrations retain destination/callback pairs through private
wrappers, rather than independently joining those operands. Externally
supplied parameters, missing bodies, recursion and analysis limits remain
unresolved. The report keeps lexical update sites and contextual
`update_effects` separately. [Source-effect results](../../../experiments/sc-static-calls/SOURCE-EFFECTS.md).

Exact object addresses pass through private actual arguments and defined
returns. Constant descriptor loads use their initializer; mutable reads keep
their uncertainty. Private store destinations and stored values stay paired,
so a proven write to another object cannot add its method to this object.
Known direct callers also constrain storage effects after a helper is exported
or its address is taken. Their enclosing layouts cannot disappear with a
linkage change. Open inputs still require their native aggregate storage
contract; actual callers cannot supply a missing public contract or close its
callable values.
Nested record/array subobjects and union members contribute initializer leaves
at their BTF byte offsets; nested fields keep their nominal record identity.
Union indexing recovers candidates without proving an active member or closing
alias effects. Constant LLVM GEPs also retain initializers of the exact source
storage type when an image VAR record is unavailable.

When an update loads its key and callback from the same source record, discovery
partitions those reads by initialized object. The partition follows matching
actual arguments into a private wrapper's caller. Key stores keep their whole
residual callback domain; copies, partial writes and atomic replacements that
may overlap the key retain the ordinary domain. Writes to other fields do not
break the pairing. This refines candidate dependencies only: public inputs,
mutable key memory and unattributed writes remain unresolved, and no object
projection becomes a pointer fact or a closed binding.

Write intervals retain dominating integer comparisons, every source input of
a private scalar parameter, casts and PHI edges. A unit-increment loop is
bounded only when all initial values lie below its checked endpoint; low-bit
comparisons must equal the counter throughout that interval. Unknown inputs
and skipped endpoints remain unresolved. The full native byte span still
checks extents and callback overlays; these facts supply no pointer authority,
nominal type or callable prototype.

Discovery includes `tracepoint_probe_register_prio_may_exist`, alongside
register, priority-register and unregister. Complete producing flows and
private caller paths are stored once in `registration_effects`; per-binding
registration rows summarize candidates and reference their shared effect.
Reads of a tracepoint and its probe through the same native descriptor retain
their initialized object/value pairs, including callback objects reached
through pointer fields. Explicit destination stores retain the ordinary probe
domain; overlapping copies, partial and atomic writes refuse that refinement.
These positive address producers never replace mutable loads or grant pointer
authority. Unknown inputs and writers still keep the registration set open,
even when its known initialized descriptors are immutable.
`destination_closed` describes the destination value only. The registration
ledger remains explicitly incomplete, and every candidate separately reports
BTF prototype, LLVM prototype/calling convention and body compatibility.

This implements the compiler representation and relocation selection. There
is no compiled runtime drain/publication/rollback implementation here. The
runtime must admit the candidate closure before publishing the resolved
relocations, close affected caller/updater entries, drain old calls, serialize
source updates and preserve the post-drain state on rollback, following
[the repository design](../../../docs/design.md) and
[the switching argument](../../../docs/idioms/component-switching.md).
The source `__static_call_update` implementation is not replaced with an
x86 text patcher or a native callback. A closure containing that updater still
needs compiled runtime publication semantics. Views bind at publication;
shared bindings require the shared-state switching obligations in the design.

Compiler controls:

```
python3 tools/componentizer/static_calls/test.py --plugin OUTPUT.so \
  --census M2_CENSUS.so --splitter SPLIT --out results/sc-controls
```

Discovery results and reproduction commands:
[DISCOVERY.md](../../../experiments/sc-static-calls/DISCOVERY.md).
