# Compiling function-pointer calls

The C++ LLVM pass in `tools/componentizer/indirect_calls/lower.h` implements
closed-set dispatch using the nominal source BTF record/member and the value
flow shared with static-call discovery. [Canonical discovery](../../experiments/sc-static-calls/INDIRECT.md)
finds four closed non-field SSA flows. No canonical field set is closed yet.
[The ops-table closure test](../../experiments/sc-static-calls/OPS-CLOSURE-TEST.md)
is a synthetic compiler test with separate native/eBPF KVM runs.

For each field, initializers and every attributed store contribute possible
functions and NULL. Each function must have both the field's BTF prototype
and the call's LLVM prototype/calling convention. Unknown values, erased
writes, memory copies and opaque code effects keep the set open. Callback
arguments are reported, but their registration effects are not assumed
complete. Missing target bodies remain closure dependencies; prototype
compatibility cannot supply a body or admission.

For supported closed flows, the compiler gives each function a distinct
nonzero scalar identity and reserves zero for NULL. It rewrites initializer
leaves and complete-width stores in their original slots, keeping the
original load/store positions and ordering. Every reader must be a supported
call or equality test; opaque reads, address observations and unhandled
escapes prevent field encoding. Atomic stores and partial encodings remain
unsupported. For a non-field PHI/select, only the selector used by the call
is encoded; other uses of the original pointer remain unchanged.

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
