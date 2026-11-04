# Retained values and the BTF migration emitter

Status: **conditional memory/value argument with symbolic lemma checks**.
This is not a mechanized proof of the C++ compiler, translation validation of
its emitted LLVM, a component refinement proof or a switching protocol proof.
The [current emitter](../../../tools/componentizer/migrate/version_pass.cpp)
and prior private KVM pilots are described in the
[switching design](component-switching.md). No product code changes here.

## Representation and premises

Represent memory as an array `M : integer address -> byte`. Consider any
finite old/new layouts accepted by the emitter's plan construction. A member
has a byte offset and a positive byte extent. Retained members have a declared
one-to-one identity mapping; widths/types are equal unless an explicit plain
integer widening policy applies. Added members have zero bytes or a declared
full-width integer default. Removed members are absent from the forward map;
reverse recreation requires declared defaults.

Assume:

1. Every source/destination member interval is within its object. Destination
   member intervals are pairwise disjoint. Each retained destination is unique,
   and explicit default stores affect only introduced members in that direction.
2. The source and destination object intervals have positive extents and are
   live, valid and disjoint.
   Their physical address intervals do not wrap. The caller supplies their
   actual extents; the size arguments alone do not establish pointer bounds.
3. Source memory is stable from validation through the final load. Destination
   storage is unpublished and exclusively available to the migration. No
   concurrent source/target mutation, fault or externally visible partial write
   interrupts this abstract operation.
4. LLVM loads, stores, memset, memcpy and integer conversions have their stated
   semantics; byte order is the same for source and destination. The checked
   integer-store lemmas below instantiate little endian, matching these pilots.
5. Field identity, widening signedness and defaults are semantically justified
   by the update contract. This memory argument does not infer that contract
   from BTF names, geometry or command-line declarations.

The first premise corresponds to `ranges`, retained/default selection and the
one-to-one rename checks. The remaining premises require typed bounds, lifetime,
quiescence, authority and compiler/backend arguments outside this note. The
current C++ validator is inspected, not itself formally verified.

## Conditional retained-byte and frame theorem

Let `M0` be the **current** memory at the start of migration. For every retained
equal-width member pair `(s,t)` and every byte `0 <= i < size(s)`, the final
memory satisfies:

```
Mfinal[target_base + offset(t) + i] = M0[source_base + offset(s) + i]
```

Every explicit default has its declared integer representation at its target
offset; unspecified additions and target padding are zero. Every address
outside the destination object retains its `M0` byte. In particular, the
source object is unchanged. These statements hold for arbitrary finite object
sizes and numbers of members satisfying the premises; no byte-count limit is
introduced by the argument.

### Induction over writes

The array store law gives two facts: writing byte `v` at address `a` makes
`M'[a] = v`; every other `M'[i] = M[i]`. A member offset/extent within the
object implies that its byte writes remain inside the object. Disjoint objects
therefore imply that every destination write preserves every source byte.
Induction over the destination writes establishes source stability relative to
`M0`; it does not replace the separate absence of concurrent source mutations.

For initialization, after `k` writes, bytes in `[target_base,target_base+k)`
are zero and every other byte retains its pre-initialization value. The property
is vacuous for `k=0`. Storing zero at `target_base+k` extends the prefix by one
byte and preserves the frame. Induction to the finite target size proves the
memset result.

For each copy, use the same prefix invariant, replacing zero with the desired
source byte sequence. The store law gives the base and step; the source-frame
argument makes each read equal to its `M0` byte even after initialization and
earlier copies. A later disjoint member/default store cannot change an earlier
member. Induction over the retained member list and introduced defaults gives
the final statement. Reorder and rename affect only the declared destination
selector; there is no premise that the old layout is a prefix of the new one.

This proof treats the LLVM memory intrinsics by their specified byte semantics.
It does not verify their backend expansion. Source/target aliasing breaks the
proof: zeroing the target can erase the source before a copy. The symbolic
negative control produces precisely that counterexample.

## Integer widening and reverse representability

For unsigned `w`-bit `x`, zero extension to `W>w` has the same mathematical
value because `0 <= x < 2^w`. For signed values, write the two's-complement
interpretation as `x` below the sign bit and `x-2^w` above it. Sign extension
adds the upper one bits exactly in the latter case, so interpretation at width
`W` remains `x-2^w`. The low `w` bits are unchanged in either case. The new
member's disjoint byte interval and full-width store establish the retained
integer value; zeros elsewhere are not part of that value.

For a **current** wider value `y`, the emitter's reverse predicate is:

```
extend_w_to_W(truncate_W_to_w(y)) == y
```

For unsigned values this is equivalent to `0 <= y <= 2^w-1`; for signed
values it is equivalent to `-2^(w-1) <= y <= 2^(w-1)-1`. On that domain the
reverse conversion preserves the mathematical value. All six increasing
width pairs from `{8,16,32,64}`, with both signedness choices, are checked
symbolically. These are all values of each supported fixed width, not samples
at its endpoints.

Every reverse representability check precedes memset or a target store.
Consequently, if any checked member fails, the target remains unchanged. The
symbolic all-guards-before-writes check models that ordering; a deliberate
write-before-the-later-check variant has a counterexample. This is a manual
correspondence to the emitter's `values`/`copy`/`invalid` blocks, not an analysis
of arbitrary LLVM control flow.

The integer-address overlap predicate is also checked against interval
intersection for arbitrary positive extents and nonwrapping mathematical
addresses. The actual emitter uses ordered unsigned machine endpoints and
subtraction. With valid nonwrapping extents, an ordered subtraction has the
same distance as its integer interpretation. This connection is argued here;
the SMT interval lemma does not verify pointer provenance, the C++ arithmetic
that reads BTF extents, or machine access validity.

## Reverse state and semantic limits

Apply the theorem again with the reverse invocation's **current** source
memory. It preserves current retained values, not the pre-forward snapshot.
An added field omitted on reverse is not restored elsewhere; a removed field
recreated on reverse receives its declared default, not its obsolete bytes.
Counterexample controls show the failures of restoring a stale snapshot,
overlapping a retained value with a default, and ignoring source stability.

This is a representation theorem. It does not prove that an omitted field is
discardable, a default preserves abstract state, new code cannot produce an
unrepresentable reverse value, or retained pointer bytes still point to live
objects. Pointer-containing equal-type members can be copied bytewise while
the reference graph becomes invalid after relocation. The
[reference and address-observation obligations](component-switching.md#reference-graph-preservation-and-relocated-objects)
still apply. Atomic/volatile accesses, shared ordering, union-arm meaning,
flexible extents, encoded references and live registration rebinding require
their own arguments.

## Reproduction and proof scope

[Symbolic test script](../../../experiments/m2-busybox-set/check-migration-lemmas.py)
constructs the negation of each lemma. Free symbolic variables in an UNSAT
negation establish its universally closed formula under the stated assumptions.
The byte-prefix base/step checks range over unbounded integer indices; the
induction that composes them for all finite lengths is written above.
The script emits only test formulas and reports, never product code.

Z3 5.1.0 reports **39 UNSAT lemma queries and five SAT counterexample controls**.
Raw input SMT-LIB, solver results, counterexample models, exact source snapshots
and emitter hash are retained in
`results/m2-migration-lemmas-20261007.tar.gz`. Reproduce with an installed
`z3-solver` Python package:

```sh
python3 experiments/m2-busybox-set/check-migration-lemmas.py \
  --z3-python /path/to/installed/package/root \
  --out results/m2-migration-lemmas-recheck
```

The solver's results and memory semantics are trusted here; no solver proof
certificate is independently checked. No KVM run or new source admission is
claimed. The stock verifier still admits actual emitted migration closures in
their checked private contexts; the symbolic lemmas do not admit code or alter
verifier semantics. Generated LLVM conformance, full abstract-state equality,
live-object migration, runtime self-handover and concurrent KVM switching
remain unproven. Complete subsystem/switch counts remain zero.
