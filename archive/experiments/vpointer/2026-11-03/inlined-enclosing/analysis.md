# Inlined enclosing-object descriptions

The enclosing-object observer discarded every source variable belonging to an
inlined helper, including its formal parameters. Those variables can describe
an enclosing object used by the current function even when the current function
has no local variable for that view. The existing observer now accepts them
only when their debug location starts in that source subprogram and its
inlining chain ends in the current function. Root formals remain excluded.

The actual value must still be a constant displacement from the checked
argument. The existing complete source member/parent relation, unique view,
Native BTF layout/alignment, caller contract, field permission, typed-store and
lifetime checks remain. This adds no executable instruction or ordinary-path
check, makes no Native provider contract, and contains no function selector.
The same observer covers intrinsic debug values and LLVM debug records.
VERIFY was actively replaying its forwarded argument/provider contracts;
`forwarded_trusted_arguments.h` and that site were left to VERIFY.

## Complete class result

Both arms freshly load all 3,471 original passing Native49/AOT51
pointer-provenance definitions: 55 KVM batches per arm, with the same retained
Native49 source-derived-storage BTF/kernel, backend, original-priority driver
and prepared cohort. The before arm runs through the current main load path;
its captured main revision and exact inputs are in
[whole-class-config.json](whole-class-config.json). This is a retained-unit
repair comparison, not a new whole-source composition of all later workstream
changes, whole-image pass, or six-number measurement.

| Metric | Before | After |
|---|---:|---:|
| Verified | 138 | 138 |
| Trusted | 3,333 | 3,333 |
| Native | 0 | 0 |
| Pointer provenance | 2,019 | 2,019 |
| Memory bounds | 53 | 53 |
| Offset bounds | 58 | 58 |

**New verified: 0; lost verified: 0. No target-class reduction is claimed.**
The complete first-rejection distribution is unchanged. The production
source-view predicate inspects every argument in every retained module,
accounting for all 3,471 roots; seven modules have different source views.
Existing eligibility/layout/read-interface checks emit one additional
contract, on `pci_mmap_resource_uc` (0 -> 1). Other roots reuse their exact
baseline objects; this is an experimental reuse decision, not a product
pre-compiler refusal.

That root still fails at instruction 7: before, �math between untrusted_ptr_
pointer and register with unbounded min value is not allowed�; after, the
same rejection names `trusted_ptr_`. The enclosing precondition is consumed,
but the unbounded index remains the first barrier. It stays trusted. This is
not a cleared first rejection or an admission gain. Per the maintainer's
correction, the next mechanism is E's bounded offsets rather than continuing
this observer merely because it emits a contract.

[whole-class-results.csv](whole-class-results.csv) joins actual load rows and
terminal manifest diagnostics for every root in both arms.
[whole-class-transitions.csv](whole-class-transitions.csv) records the cause
change; [changed-modules.csv](changed-modules.csv) records the contract change.
The G surveys found no applicable relaxed-const declaration or duplicate VAR
binding in this retained image; neither trial became product code.

## Validation and limits

The two existing focused host tests pass (160.14 seconds), with new inline
parent, wrong displacement and dynamic displacement controls inside the
existing test item. The before helper emits zero contracts on the positive
fixture and the repaired helper emits one. The production BTF pass builds.
The changed root's complete regenerated before BPF object is byte-identical
to its baseline; its LLVM body is unchanged. Executable BPF sections are
identical for all 3,471 roots. Two focused KVM loads and all 110 whole-class
batches complete. Their raw paths and commands are retained in the config and
[checks.json](checks.json). No runtime workload parity claim is needed or made.

The shared worktree still contains another workstream's pending removal of an
unrelated `graph_cache_pairs` assertion. HEAD contains that assertion but its
reader has no graph-cache mode. The focused host tests ran with that pending
removal; this commit preserves the foreign hunk and does not claim that clean
HEAD's pre-existing graph-cache problem is fixed. The new inline controls also
ran directly against the frozen before/after helpers.

A brief node `will` NotReady interval interrupted command streams; actual
Workspace access subsequently returned with a fresh Lease. No node/Pod
restart, power action, credential change or other-workstream interruption was issued.
A superseded repeated-BTF preparation was stopped after replacing its work
with the complete production-predicate census. Interrupted/failed diagnostic
attempts receive no verifier outcome credit. The final complete receipts own
the reported results.

## Cleanup and next mechanism

Reclaimed **49,025,024 allocated bytes** this turn: 18,632,704 from superseded
owned trial outputs and 30,392,320 from finished owned build/test scratch.
[cleanup.json](cleanup.json) records each path and the inode accounting.
Own `/var/tmp` build/test scratch was removed after its jobs completed; the
retained inputs, receipts and SDK remain under `/workspaces/vpointer-inputs`.
Other workstreams' scratch and queued inputs were untouched.

Next inspect the generic rejection of variable BTF offsets when the complete
possible read span is bounded numeric storage. Reuse ordinary bounds and
scalar-region proofs without inventing ownership or relaxing pointer loads,
stores, field authority or lifetime checks. The index on this PCI root is
unbounded and receives no automatic exemption.
