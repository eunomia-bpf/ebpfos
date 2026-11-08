# Compiling function-pointer calls

The C++ LLVM pass in `tools/componentizer/indirect_calls/lower.h` implements
closed-set dispatch using the nominal source BTF record/member and the value
flow shared with static-call discovery. [Canonical discovery](../../archive/experiments/sc-static-calls/INDIRECT.md)
finds 23 closed non-field flows, including 19 private callback parameter calls.
No canonical field set is closed yet.
[The ops-table closure test](../../archive/experiments/sc-static-calls/OPS-CLOSURE-TEST.md)
is a synthetic compiler test with separate native/eBPF KVM runs.

For each field, initializers and every attributed store contribute possible
functions and NULL. Each function must have both the field's BTF prototype
and the call's LLVM prototype/calling convention. Unknown values, erased
writes, memory copies and opaque code effects keep the set open. Callback
arguments are reported, but their registration effects are not assumed
complete. Missing target bodies remain closure dependencies; prototype
compatibility cannot supply a body or admission.

Field-copy effects form a finite graph of nominal record/member pairs.
Initializer/store values seed possible functions and NULL; unions of target
sets and unresolved inputs propagate along copy edges to a fixed point.
A cycle alone introduces no unknown value: its contents still come from its
initializers and incoming stores. An unresolved input propagates through
the cycle. Fields without any known function seed cannot supply an admitted
call, and partial-width loads/stores remain unresolved. This source-value
argument does not resolve unknown memory writes or registration effects.

A named source object restricts a copy's input to that object's initializer
and every store that can reach it. A store proven to address a different
global cannot supply this read; an unresolved destination may address it and
remains included. Private caller contexts preserve these address/value pairs.
Instances within one global array remain combined. Missing or unmapped
initializers and incompatible source prototypes remain unresolved and
propagate through copies. This refines producing values; each field call
still uses every function actually stored into its nominal record/member.
Publication dependencies retain the source field even when a particular
copy reads only one of its objects.

For supported closed flows, the compiler gives each function a distinct
nonzero scalar identity and reserves zero for NULL. It rewrites initializer
leaves and complete-width stores in their original slots, keeping the
original load/store positions and ordering. Every reader must be a supported
call or equality test; opaque reads, address observations and unhandled
escapes prevent field encoding. Atomic stores and partial encodings remain
unsupported. For a non-field PHI/select, only the selector used by the call
is encoded; other uses of the original pointer remain unchanged.

A private helper with no address-taking has exactly its direct IR callers.
Callback parameter sets therefore contain all actual arguments from those
callers, including private forwarding helpers. Exported and address-taken
helpers retain an externally supplied input. Defined call results use their
own actual arguments when following return values; constant selects keep
only their selected arm. Static-call update and registration destinations
remain paired with their callbacks through private caller contexts.

Parameter encoding requires every producer and parameter use to be supported:
direct dispatch, private forwarding, a closed field store, or function/NULL
equality. Address observations, escapes and raw-pointer ABI attributes refuse
the entire channel. The representation induction extends across each actual
argument and forwarding parameter, so a field writer reached through a
private callback constructor stores the identity of the original function.
Defined return effects are discovered but not yet encoded.

An argument used only to store a function value or test its equality needs
its code representation, not a readable memory object. Its physical BPF ABI
may therefore carry the original 64-bit representation in a caller-owned
scalar slot, retaining the logical function-pointer prototype for linking
and target analysis. This transport does not assign new function identities
or close a target set; any earlier closed-channel encoding remains unchanged.
Every source store, equality and operand-producing effect stays in place.
Exact direct forwarding can use the same representation when every reached
formal has a complete code-only use graph. Available definitions are checked
again; extracted declarations require the existing code descriptor and real
function-pointer source type. Compute these facts before rewriting any callee,
so a leaf's new scalar packet cannot hide a caller's original uses. Musttail,
operand bundles and unknown forwarding remain outside this transport.
[Relay control/CSV](../../../experiments/v-verifier/CODE-FORWARDING-20261010.md).
No data-pointer argument, address observation, indirect invocation, pointer
arithmetic, atomic store or unknown forwarding is covered by this rule.
Observed annotations and special ABI promises remain excluded. Available
bodies must be rechecked after extraction, including prepared declarations
whose real definitions later acquire an unsupported use. Destination write
authority and every eventual invocation still require their existing proofs.
The source width, integral address space and closed value-use graph establish
bit-for-bit transport; no function prototype is treated as a sized data type.

For supported field copies, the compiler encodes the whole dependency group
or refuses it. Each copied load then carries the identity of its original
function, and the destination stores that same identity at the original
position and ordering. The argument holds inductively across any finite
execution of a copy cycle. An unsupported reader, writer or source field
prevents a partial encoding of the group. Registry source-field edges retain
the publication dependency through copied callbacks.

The local preservation argument is by induction over the supported value
flow. A function constant encodes to its unique identity, NULL to zero, a
select chooses the same arm, and a PHI chooses the same predecessor. An
encoded store followed by a load therefore supplies the identity of exactly
the original stored function. Existing NULL guards and equality with known
functions retain their results. A singleton calls its only target directly;
a larger set switches on the identity and calls that target directly with
the original arguments, return value, calling convention and attributes.
The switch's unreachable default corresponds to an undefined source call
through NULL or a value excluded by the closed-set premise. It supplies no
native fallback. This argument depends on complete write/read attribution;
the canonical image's unresolved effects do not satisfy that premise.

The dispatch helper and every target are ordinary executable bodies in the
closure graph. M2 requires their admission evidence, and product closure
extraction retains them. The stock verifier checks the resulting entire
program with its normal rules and budgets. The fixture covers 64-bit
function-pointer storage; it does not establish arbitrary source/BPF layout
compatibility or arbitrary kernel entry contexts.

Whole-object code-transport marks remain on addresses derived through GEPs,
PHIs, selects, freezes, numeric casts and arithmetic carrying pointer bits.
A native declaration on an integer-derived address cannot erase its marked
storage origin; narrowing and mixed inputs retain the refusal as well. This
propagation recovers no pointer identity, allocation bound or callee type.
A native record stride does not establish data-only
storage when its source object carries an unmapped code address. Such writes
retain an unresolved effect; neither a data span nor a complete callback-field
domain is inferred from the derived pointer's native type.

Coincident source declarations may describe both a record and its containing
object without selecting a nominal pointer type. For indexed data effects,
a dominating record declaration can establish the physical stride only when
its complete native layout matches. Every retained containing domain must be
entirely data, and the full access must fit a gcd(stride, 2^64) alignment cell.
The same proof applies to non-wrapping indices lacking nominal identity.
An explicit view refusal, callback anywhere in a parent, erased code value or
unavailable input remains a refusal. This selects no field, callee, allocation
bound or generated pointer permission.
Code transport through such an indexed seed protects every retained source
record/container, including when the seed's nominal type is unresolved.

Projecting a write onto a native array member requires source facts placing
every variable subscript within that member, after GEP's signed extension to
the pointer index width. An `inbounds` GEP bounds the allocated object, not
each array member: an index can reach an adjacent callback slot. Unbounded,
negative, crossing or overflowing index ranges retain an unresolved write;
the declared array extent cannot exclude callback effects. This analysis
changes no pointer identity or generated source access.

The typed field registry records prototype, target identities/code, source
store writers, initializer objects, reader functions and dispatch code.
These are publication dependencies:
adding a target requires compiling and admitting its dispatch, its reader
components and the writer/initializer components together. Source stores selecting existing targets retain their
source synchronization. Entry identities, retained callable values, object
ownership, per-process views, drained epochs and rollback must follow
[the switching protocol](component-switching.md#function-pointer-dispatch-is-part-of-publication).
The registry is compiler data; live runtime publication/rebinding is not
implemented or tested by this pass.

The typed parameter registry records producer functions and the receiving
function/argument alongside its BTF prototype and target set. These source
producer dependencies must participate in the same publication transaction
as field writers and dispatch readers when a new target is stored.

Positive constant record indices use the same complete native storage-domain
proof as variable instances. The compiler subtracts the proved non-wrapping
record stride only for effect coordinates; actual addresses and instructions
stay unchanged. Every applicable source view must match that entire record,
and every projected byte remains within it. Unknown callback writes retain
their field obligations, including code transported in scalar fields. This
proves neither allocation capacity nor a call target.


Compiler registry dependencies use source identity/prototype references,
resolved through their source-function dictionary. Readers, writers and
parameter owners are dependencies rather than stored callable code. Target
code references and actual source callback values retain their separate
materialization and closure obligations. This prevents a registry reader from
creating a false native function-pointer initializer while retaining every
publication dependency.

For already-declared native entries, Linux addressability retention is removed
only when the linked ELF has discarded `.discard.addressable`, every source
body is available, and the local pointer marker has no runtime uses. The
compiler removes the marker and its retention-list entries rather than emitting
an unrelocatable code value. Actual callback initializers still defer imports;
missing images, unread bodies and surviving sections preserve the obligation.

Registry target descriptions also carry source identity/prototype references.
Publication resolves each symbolic target to a verified compatible export;
the descriptor itself is not a stored callable address. Source callback values,
direct call operands and the metadata's complete target dependencies retain
their existing checks. Open sets and unresolved prototypes remain open.
