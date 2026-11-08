# Kernel writes

The end-state rule is [checked typed pointer stores](memory-model.md). L1
checks the active function's exact source write set; the generic verifier
checks destination bounds/nullability and stored pointee type, address space
and modeled reference/RCU lifetime before granting a write. A field grant
cannot make scalar bits into a pointer or extend a scoped lifetime.

Kernel `094d11884` removes the destination-only write hook. The compiler's
named write-set rows are bound to libbpf's final `func_info` order before
`BPF_PROG_LOAD`, rather than giving all globals one union of permissions.
Fields without a checked shared non-null fact remain nullable; only a source
condition can refine a nullable destination. No compiler guard is inserted.
Fresh construction or exclusive mutation supplies no stronger fact until its
obligation is checked. **Safety-proof annotations added: 1**, the checked
current-task field obligation recorded in [memory-model.md](memory-model.md#per-cpu-helper-counterexample-and-correction-2026-10-11).

| Rule | Newly admitted in WK | Differential |
| --- | --- | --- |
| Typed stores, function-scoped authority, nullable reloads, no RCU lifetime escape | Awaiting WK; no gain attributed | Canonical two-level read and source-checked insertion each 64/64 against separate native Linux |
| Original-area CPU field writes | Scoped `bpf_preempt_disable` admits; WK increase pending | Five families, 5,120 separate-native private record matches |

[Complete matrix, messages and CSV](../../archive/experiments/u-imports/typed-store-landing-20261010.md).
Canonical LRU/hlist/rbtree controls retain their actual failures; typed CPU
storage now uses the original area's typed root and field offsets
([control and CSVs](../../archive/experiments/u-imports/percpu-area-effects-20261011.md));
dynamic producers and construction/publication proofs remain open. Protected
typed reads can return zero where native faults; valid-object comparisons do
not resolve that difference. [Retired destination-only controls](../2026-10-10-destination-only-memory-model.md).

## Type-level write authority

[Option F](../../../docs/design.md#verifier-guarantee-scope) is implemented as an optional
pre-load authority builder, not a new verifier rule. For a function `f`, let
`W(f)` be its original exact `(type, offset, width)` permissions and `T(f)` the
BTF types independently recovered from its original source writes. For the
replacement's requested writes `R(f)`, the builder supplies
`W(f)` together with requests in `R(f)` whose type belongs to `T(f)`.
Existing exact permissions survive incomplete type recovery. A read, a new
replacement write or another function's source supplies no member of `T(f)`.
The implementation is `tools/componentizer/effects/type_authority.h`.

The optional `type_authority_subobjects.cpp` builder also accepts an image BTF
argument before those five table arguments. When a request uses an enclosing
layout as its destination type, it follows BTF value members and fixed array
elements to find a complete contained object whose type belongs to `T(f)`.
The entire requested span must lie inside that object. It grants only that
measured span, never the enclosing layout's other fields. It does not follow
pointers or project through unions, and it supplies no type from another
function, a read or a generated caller. The same table parser and output
writer serve both builders; the original CLI still uses direct type membership.
Neither builder is invoked by the default compiler or loader.

Type recovery follows source address computations, casts and agreeing
alternatives, stopping at a loaded pointer whose pointee has a different
source type. An unknown destination remains unresolved. In particular, a
write outside a leading embedded record does not establish the enclosing
type from that leading record alone. The original direct-type-only builder
therefore grants neither of the two historical whole-image requests. The
subobject builder can recognize contained storage without adding the enclosing
type to the source-written set; recovery must not invent a container type or
attribute a callee's writes to its caller.

Equal-sized LLVM records can share a name after optimization. When an
original argument's complete debug record conflicts with a GEP record of
the same size, both the F type inventory and the exact source-layout
fallback withhold that GEP's nominal type. This includes pointer joins and
possible real source casts; the optimized evidence does not distinguish
them. Independent argument and global bindings remain available. No new
nominal type or field is inferred by this filter. The
[whole-source comparison and controls](../../archive/experiments/u-imports/wave17-20261027/analysis.md)
record the conservative losses and distinguish canonical source tables from
the prepared and terminal tables actually supplied to the loader.

A complete source struct with exactly one full-sized record member at offset
zero supplies positive identity for that child record. Typedefs can name the
child, but unions, bitfields, arrays, incomplete records and additional members
do not qualify. The child still needs the ordinary matching BTF layout; this
neither infers an enclosing object nor supplies pointer trust or bounds. The
[member-identity controls and whole-source comparison](../../archive/experiments/u-imports/wave18-20261027/analysis.md)
retain arbitrary-cast counterexamples and show that recovered F authority does
not override differential effects containment.

The existing binder maps each function's rows to the final BTF `func_info`
index before `BPF_PROG_LOAD`; a missing function supplies no authority and
ambiguous ownership fails. At a store the kernel still checks the active
subprogram, destination type, exact offset and width, writable/non-NULL
state and modeled lifetime. The ordinary typed-store checks separately
validate bounds, stored pointee type, nullability, address space and modeled
reference/RCU/ownership conditions. Widening the permission set changes none
of those transfer checks. Under their existing assumptions, a newly permitted
store has the same typed-memory obligations as an original permitted store.
This is a conditional safety argument, not a proof of general object lifetime.

The differential checker does not consume `T(f)` or the expanded permission
table. It compares change-dependent effects against the original source and
resident versions, so a permitted new field can still fail containment.
F also supplies no [loop progress assumption](protocol-loops.md). Function
tiers emitted by the builder describe pre-load preparation, not actual
verifier reliance or admission. Type-version, context and co-running checks
remain independent link obligations.

The [F evidence](../../archive/experiments/u-imports/type-authority-20261026/analysis.md)
contains eight focused KVM load verdicts: exact-field versus same-type scalar
and typed-pointer cases, forged/partial pointers, and unrelated owners/types.
No F program executes in that run. The source cases show two expanded
permissions that the differential contract still refuses. These controls
are not a whole-image gain or a proof of all store forms. The
[state review and evidence CSVs](../../archive/experiments/u-imports/loop-state-20261026/analysis.md)
map these existing observations to the argument; matched post-A–D whole-image
admissions and frozen-name binding results remain pending.

The [contained-type continuation and CSVs](../../archive/experiments/u-imports/scope-embeddings-20261026/analysis.md)
find two source-written records inside the verifier's per-CPU layout and
grant two requested spans, retaining every original row and both frozen name
sets. The exact original objects then reject at the existing per-CPU offset
and member-bound checks. In particular, permission for a two-byte store does
not permit crossing the end of a one-byte BTF member. There is no new F
admission or whole-image acceptance. Actual C/LLVM controls also show that a
new field of the contained record can receive F permission while still
failing the independent differential effects contract.

The [helper and selector continuation](../../archive/experiments/u-imports/helper-closure-20261026/analysis.md)
finds that the hrtimer source IR already has separate byte stores and exact
one-byte permissions. The backend merges them because the existing width
pass lacks a layout root for the stock per-CPU selector result. An optional
standalone selector-root adapter resolves the actual image VAR and reuses
that pass; it changes 28 internal retention flags in eleven prepared-source
functions, with no added source stores and no affected frozen-list member.
It is not called by the default compiler. All three already-compiled class
members are tested; eight others retain earlier compiler stops. A fresh
hrtimers_cpu_starting pair gains admission with the original permission table,
while F alone still reaches the member-bound refusal. The regenerated control
has different instructions from the saved WK object, so this is a fresh-input
result, not an exact WK repair or a whole-image gain. Stored-value checks,
atomic/volatile exclusions and verifier budgets remain unchanged.

The [matched-input continuation](../../archive/experiments/u-imports/matched-inputs-20261026/analysis.md)
replays the original closure and driver placement with the frozen compiler.
All four controls now match the saved WK ELF objects byte for byte. Width
retention admits the hrtimer root with original permissions; F alone still
fails the member bound, and the per-CPU offset control still rejects. The
other two compiled class members keep their original unresolved imports.
This removes the earlier input mismatch without establishing whole-image
acceptance, changing default compilation or requiring a new F grant.
