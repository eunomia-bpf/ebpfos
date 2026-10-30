# Capability objects and their addresses share source identity

Question: can a source capability contract naming a lock object compose with
a call using that object's address without treating the forms as separate
resources or conflating pointer storage with its pointee?

The preceding cleanup experiment retained an overlap rejection for these
forms and used a typed pointer expression in its Native fixture. The focused
baseline here makes the object-valued tag explicit: acquire through
`&global_guard`, then release through a contract naming `global_guard`.
`before.log` reproduces its unresolved summary. `before-cause.log` extracts
the retained baseline error, `source resource storage overlaps`. The baseline
assertion stops at this direct case; it does not establish all later negative
outcomes.

Setup: [config.json](config.json) records Clang/LLVM 18, existing source and
summary build commands, retained Linux 7.1.8 KVM image and reusable source,
facts, types, LLVM and generated checker. The existing alias fixture adds
object-valued source tags, pointer calls and a source forwarding helper,
plus distinct-global, duplicate-acquire, pointer-slot and partial-overlap
controls. Existing IRQ sharing, cleanup, scalar, blocking and alias controls
remain in the same source and guest paths. Native declaration effects remain
explicit trust premises, not proofs of their bodies.

The shared `resourceIdentity` function now assigns a typed non-pointer
capability object and `&object` the same structural identity. Existing global,
member and parameter/local binding rules still determine which object it is.
An address of a pointer slot retains separate treatment; it is not the
pointee. By-value arguments, unknown loads, casts and unproved aliases receive
no new identity or ownership. Different subobjects keep their paths, and the
existing storage-overlap rule remains intact. This normalizes an exact source
object relation rather than merging resources merely because their storage
ranges overlap.

The same change also lets the existing resource solver see repeated
acquisition through mixed forms as repeated acquisition of the same lock.
Different globals remain different resources, so a release of another lock
still needs that caller scope. No resource transfer or checker rule changes.
The canonical labels for addressed objects now use the object's identity
without an extra address wrapper; existing focused expectations were updated.
Historical certificates retain their historical labels. Comparisons or
composed certificates need consistent producer output, with no new gate or
provenance mechanism added.

| Focused check | Result |
| --- | --- |
| Baseline pointer acquire/object-valued release tag | Unresolved overlap reproduced |
| Pointer acquire/object-valued release tag | Accepted; balanced resource state |
| Object-valued acquire tag/pointer release | Accepted |
| Stable local pointer and source forwarding helper | Accepted with the same global object |
| Different global released | Caller-scope mismatch still rejected |
| Duplicate acquisition through object/address forms | Resource solver still rejects acquisition while held |
| Address of a global pointer slot | Remains unresolved; no source certificate |
| Partially overlapping lock subobjects | Existing overlap rejection retained |
| By-value copies, loaded pointers and escaping/mutated aliases | Existing negative controls retained |
| Existing source/context, cleanup and IRQ-sharing controls | Pass |
| Ordinary and observed executable LLVM | Unchanged |
| Existing Lean context/resource targets | Check successfully |
| Generated valid and rejected contracts in real KVM | Pass |

[Results](results.csv) links the final checks. Source units assert absence of
certificates for unresolved pointer storage and partial overlaps. KVM runs
the unchanged C metadata checker on generated valid and rejected contracts;
it does not execute the source/native/BPF lock bodies. The packed partial
overlap is a diagnostic source control, not a body-execution claim.

Limits: structural source identity, typed AST accuracy, CFG/call coverage,
Native effects and code-generation correspondence remain premises. Existing
Lean models build without a new source-identity correspondence theorem. The
rule establishes neither lifetime nor write authority, reference/token
ownership, general pointer-valued cleanup relations or full F8. It does not
resolve every alias or different spelling of subobject access. Overlap and
ambiguous-root restrictions remain. Graph cost and whole-image gain are
unmeasured. No compiler lowering, verifier, JIT, runtime checker, kernel,
tier, budget or ordinary call-path change is made. MEASURE owns coverage and
program-context parity; the coordinator owns the full suite.

Conclusion: one shared identity rule composes typed object and address forms
for the same capability while preserving missing ownership, pointer-slot and
overlap obligations.
