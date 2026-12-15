# Next-step engineering plan (2026-12-13)

This document records the post-baseline roadmap for eBPFOS across safety
guarantees, verified-scope completeness, and open-source engineering
discipline. It complements [staged-plan.md](staged-plan.md) and
[verifier-scope.md](verifier-scope.md). Existing `paper/` artifacts stay
frozen during this phase.

## Track A (P0): Remove compiler trust from verified safety TCB and harden `safe` policy

In the baseline design, several whole-kernel contracts and annotations are
emitted by LLVM passes and accepted by the verifier. For dynamically loaded
`safe` components -- and progressively for verified base-kernel subsystems --
the compiler must be treated as an **untrusted hint and contract generator**,
with the kernel verifier serving as the sole safety trust anchor:

1. **Separate base-kernel facts from untrusted component inputs.**
   Base-kernel BTF (`vmlinux` prototypes, sleep primitives, and policy
   ownership tables) is fixed at boot. Under `safe`, dynamically loaded
   components are untrusted inputs: the verifier must reject or ignore
   component-supplied relaxation or privilege annotations.
   For callback downcasts, the [entry proof](../../formal/Instances/EBPFOS/SafeEntry.lean)
   requires a resident binding for the table, slot, argument and member
   offset. The component cannot enlarge the object by changing the load.
   For one callback registered at several slots, `shared_path_iff` proves
   that intersecting the relative byte ranges and matching each argument
   slot is equivalent to checking every registration. The resident
   subsystem must supply the complete, nonempty set of entries.
   With a fixed context load that admits a direct read, `checkReuse_iff`
   characterizes which registration changes preserve all accepted paths
   up to a given number of signed immediate additions. `firstLoss`
   computes the shortest failing addition count or establishes reuse
   for every finite count.
   With a fixed resident layout and the correct old window, resolving
   only new registrations gives the same first loss. For a nonempty
   replacement, a single new registration witnesses any such loss.
   Newly enabled reads still require the updated window.
   To refresh the range, two current entries can certify its endpoints
   after intersecting the old window with new registrations. With a
   full scan on failure, `refresh_eq` gives the exact updated window
   for any pair of hints under the same resident layout.
   When type sizes change but the bindings stay fixed, `refreshSizes_eq`
   proves the same result by revisiting new registrations and those
   whose prototype or enclosing type may have changed size. The resident
   change set must include every size change, including missing sizes.
   Under the same assumptions, `recheckSizes_iff` decides whether every
   previously accepted read up to a given addition count remains valid.
   This reuse check needs the old range but no new endpoint hints.
2. **Independent B1 (`fn:sleepable`) transitive-closure verification.**
   Replace blind trust in compiler-emitted `fn:sleepable` decl tags with a
   direct call-graph closure check against the fixed set of blocking kernel
   primitives (`__schedule`, `might_sleep`, `schedule_timeout`, wait/mutex
   primitives): if `f` calls `g` and `g` is sleepable, `f` must be marked
   sleepable or admission fails.
   The [B1 proof](../../formal/Instances/EBPFOS/SafeSleep.lean) derives this
   mark from resolved edges even when all local tags are absent. Its
   [premises](../../formal/Instances/EBPFOS/README.md#static-premises-and-their-checks)
   include complete target resolution and correct resident blocking facts.
   The closure also covers explicit sleep and mutex acquisition. With
   balanced frames, a typed start and sound native effects, a blocking
   operation requires zero spin-lock and RCU depths in the current state
   and at each suspended return point. Interrupts may be off on return.
   With a fixed resident boundary, `Incremental.valid_refresh` proves
   that recomputing marks for changed owners and their callers agrees
   with a full analysis, including after deleting edges from cycles.
   Each call still needs its current context checked. For an untrusted
   cache, `checkHint_eq` proves that validating the blocking paths and
   checking for omissions, with a full scan on failure, preserves the
   decision for every supplied list.
   The [guest cases](../../runtime/tests/test_b1_closure.py) exercise the
   kernel separately, including sibling calls inside an RCU read section.
3. **Bidirectional modular contract verification (`nonnull`, `readonly`, `buf+len`).**
   Treat compiler-inferred argument and buffer-length contracts as untrusted
   hints: verify preconditions at every call site (direct calls and typed
   indirect operations tables) before allowing callees to rely on them.
   The [method contract proof](../../formal/Instances/EBPFOS/SafeFields.lean)
   checks each branch against the resident slot's complete target list.
   A replacement preserves all callers of the old slot if and only if
   the new list is nonempty and every method accepts the old length
   interval without requiring additional write permission. This assumes
   unchanged caller contracts and accurate target resolution.
   The [operations map proof](../../formal/Instances/EBPFOS/Operations.lean)
   distinguishes deletion from a present row with no method overrides.
   It derives the whole edit from the individual field checks. A failed
   attempt preserves the prior row and contributes no dispatch targets.
   For serialized edits, checking the original target and all installed
   targets of a slot covers exactly the calls possible between edits.
   When observation starts later, the current binding and subsequent
   edits determine the required indirect arms. At a reached branch in
   a fixed checked program, each such target satisfies the call policy
   and each forwarded buffer meets the final method's demand.
   The proof assumes a fixed native table and resolved method bindings.
   The [return proof](../../formal/Instances/EBPFOS/SafeResults.lean)
   bounds a forwarded read by the extent promised at each call. A stack
   result must still point into a live outer frame at the declared signed
   offset. For stack-passed arguments, the last store touching the
   selected slot must save the same complete pointer on every path
   into a call. Across finite nested branches, checking shared stores
   once after each join agrees with replaying every path separately.
   For a complete write sequence with accurate pointer payloads,
   `loaded_borrow` derives the caller's read bounds from the eight
   bytes loaded at the selected slot and the signed displacement.
   If the argument stores also miss the selected field, the certified
   reader returns the value that preceded those stores.
   A nullable typed result needs a null check before use. Each
   physical return register supplies its own read-only bound. Decoding
   and complete coverage of return sources remain assumptions.
   For an integral pointer converted to an address word, the return
   proof checks every use of that word. A full-width equality or
   inequality against zero can discharge the null guard for a selected
   result. The argument identity and read extent still need independent
   evidence.
   If the bitwise OR of two full-width addresses is zero,
   both are null. A nonzero OR alone cannot identify which result is
   nonnull. An independent null test on one recovers the other guard.
   For a choice among nullable returns, the proof follows all incoming
   edges, including cycles. At least one producer must be reachable.
   Each possible producer must be verified and declare either null
   alone or the requested type.
   The common declaration is inferred before checking the requested
   type. Reordering or duplicating alternatives leaves it unchanged
   when the reachable producers, verified status and decoded claims
   agree.
4. **Policy-owned B3 write allowlists.**
   Move shared-object field write allowlists from component-emitted decl tags
   to kernel/operator policy definitions (or statically verified private
   ownership), so a submitted component cannot grant itself write access to
   arbitrary shared fields under `safe`.
   The [entry store proof](../../formal/Instances/EBPFOS/EntryStores.lean)
   applies entry load bounds to word stores. An operator grant and a
   matching write request cannot extend a direct entry's prototype.
   Even when a callback can use a larger enclosing object, the store
   still needs write permission for the field on that type.
   A shared writer must pass at every registered entry. For aligned
   objects, the check is independent of the eventual base address
   and covers the store through exit at each entry. Given a checked
   table of live objects, the argument and resident member offset
   identify the writable object. Even a store of the existing value
   must miss every other listed object. A borrowed B2 reference
   preserves the lookup across table changes when each reference
   corresponds to the live allocation and its storage and permissions
   remain stable. This covers intermediate removals of other objects.
   The [B3 proof](../../formal/Instances/EBPFOS/SafeFields.lean) checks
   field grants and buffer requirements across forwarding calls.
   For certified word stores, it resolves the operator's field names
   against the resident layout and identifies the final callee's request
   for every store overlapping the observed object. With consistent
   aliases, an aligned word without a grant receives no stores, even
   if a writer would restore the original value.
   For a fixed table of live objects, the [resident checks](../../formal/Instances/EBPFOS/SafeFields.lean)
   derive alias consistency for all listed objects by checking adjacent
   extents and binding typed writable arguments to their original bases.
   Replaying all stores reconstructs memory. Each store fits in one
   writable object, so a type grant leaves read-only instances untouched.
   Extracting accurate object and argument facts remains open.
5. **B2 lock, RCU, and refcount pairing plus loop/downcast boundaries.**
   Extend `safe`-mode pairing beyond basic locks to cover RCU read-side
   sections, inherited-lock non-release, and reference counts. Constrain
   `protocol-loop` termination assumptions and `container_of` downcasts via
   explicit ops-table / subsystem entry contracts rather than unconstrained
   compiler annotations.
   The [B2 proof](../../formal/Instances/EBPFOS/SafeFrames.lean) covers
   non-transferring frames. For each lock, reader or reference held on
   local entry, `inherited_history` excludes both acquisition and release
   of that token throughout every finite prefix, including nested calls.
   This assumes consistent token identities across aliases.
   For mutexes and spin locks, the frame proof checks that distinct
   tokens name distinct locks and compares every acquisition and release
   with independently resolved instruction facts. This transfers the
   pairing and inheritance guarantees to lock identities. Extracting
   those identities and site facts remains open.
   Given a fixed mapping from names to objects, the frame proof also
   counts references and readers separately for each object. No prefix
   from a verified local entry releases more than it acquires, including
   inside nested calls. The counts agree at the outermost return.
   Checking each node's simultaneous holdings against a limit suffices
   for bounded replay. Along a given path, replay succeeds exactly when
   every visited state fits, including the state after the last step.
   For a given typed path, the exact capacity is the entry count plus
   the peak increase. Segment summaries compose in execution order and
   give the same answer for every split of that path.
   A checked relocation preserves the order of changes across slots
   for each object and kind. With a checked inverse on a closed region,
   joining the saved prefix and the work done in the replacement gives
   the exact capacity needed along the restored path.
   A closed region containing the current instruction and every saved
   return address can bound all continuations from one entry or pause.
   Unreachable nodes may inflate the bound. If one execution reaches
   it, `region_minimum` proves that every smaller capacity fails.
   The [polling proof](../../formal/Instances/EBPFOS/SafePoll.lean)
   derives the instruction bound for a counted poll and isolates the
   producer progress assumption needed by an unbounded poll.
   Under that producer contract, a counted poll always observes a
   zero exactly when its initial count reaches or exceeds the product
   of the work and service bounds. A smaller count still terminates
   but can exhaust its reads while the flag remains busy. At block
   exit R2 distinguishes the two outcomes. For a deadline at sample
   index `d`, a guaranteed clear exit also needs an instruction budget
   of at least `3 + 9 * d`.
6. **Real-bug negative corpus and KVM regression matrix.**
   Maintain reproducible KVM positive and negative test suites covering
   real Linux defect patterns (sleep-in-atomic, lock leak, double acquire,
   unmatched unlock, RCU mismatch, forged/missing compiler BTF tags,
   non-allowlisted shared-field writes, and verified-to-trusted escapes),
   confirming zero false passes under `safe` and unchanged `livepatch`
   compatibility.

## Track B (P1): Full-path verified scopes with zero `trusted` escapes

Per-config whole-kernel verification leaves roughly one-third of functions in
the `trusted` tier, which weakens end-to-end safety whenever a verified hot
path calls into a `trusted` callee (see issue #2).

1. **`verified -> trusted` boundary enforcement under `safe`.**
   Track cross-tier call edges at component load/publication time and reject
   (or explicitly gate behind audited base-kernel primitives) escapes from a
   `safe` verified component into `trusted` code.
   The [publication proof](../../formal/Instances/EBPFOS/SafeCalls.lean)
   shows that rechecking changed requests against a clean snapshot gives
   the same failing sites in the same order as a full scan. Each required
   entry slot must keep a verified binding even if all its callers change
   tier. The guarantee covers new executions in a fixed snapshot.
   To check a scope that requires every callee to have a verified
   local body, `LocalOnly.boundary` restricts membership to the selected
   functions and withholds all native grants. Check required roots
   under the same restriction. With complete target resolution,
   `LocalOnly.reached` gives the exact verified entry for every reached
   call. From a checked pause, `LocalOnly.resume` proves the outer
   return contract without assuming sound native effects.
   `LocalOnly.discover` follows all resolved calls from the required
   slots, including cycles. For a context-checked program, this set
   passes exactly when some selection passes. Every passing selection
   contains it. This minimum counts all call sites in a selected body,
   even on paths that do not execute.
   For fixed code, slot bindings and contracts, `LocalOnly.requirements`
   computes the bodies that must be verified. Failure means that no
   tier assignment can satisfy this local scope. On success,
   `LocalOnly.gaps_iff` proves that a selection can pass exactly when
   the current table verifies every listed body.
   For fixed code and tiers, `LocalOnly.available` follows calls
   backwards from invalid bodies. The remaining selection works for
   every group of slots that can pass. With a matching resource table,
   `LocalOnly.batch_iff` shows that slots admitted separately can be
   admitted together, even when they share callees.
   With a matching resource layout, `LocalOnly.impossible_batch_iff`
   attributes any structural failure to at least one slot. Otherwise
   the layout alone rules out the batch. For a structurally feasible
   batch, `LocalOnly.gap_origin_iff` identifies each missing body with
   a verification obligation of at least one individual slot.
   After a code or tier change, `LocalOnly.refresh_eq` proves that
   rechecking old exclusions and completing the reverse walk gives
   the same selection as a new walk for any supplied list. With
   unchanged inputs, `reuse_all` preserves the full exclusion order.
   For balanced functions, `B2.local_return_history` also proves that
   on return to the outer slot, every ordinary token acquired or
   retained since entry has a matching release. Inherited tokens have
   no changes anywhere in the trace, including nested calls.
   For a proposed continuation in the new snapshot, `published_resume`
   checks the current resource state and every saved local call against
   its callee and return position. It preserves the verified call
   boundary through the return to the required root. For an actual
   execution from entry, [trace replay](../../formal/Instances/EBPFOS/SafeFrames.lean)
   checks the resolved function and entry of the same slot in both
   snapshots. With an unchanged resource table, matching executed
   steps under renumbering and sound native effects under the same
   relation, `published_replay` derives reachability from the new
   entry and supplies the resume condition for that slot.
   Alternatively, `published_region` checks a finite set closed under
   branches, local calls and returns. A single check then covers all
   reachable pauses from the slot, including those inside loops,
   without requiring a log of executed instructions.
   For rollback, checking the inverse mapping on the region's instruction
   indices, owners and call targets also covers pauses reached after
   the replacement continues running. Immediate rollback recovers
   every saved callee and return address. After further execution,
   `rollback_after` gives a continuation from the original pause
   with the same per-token changes. The restored snapshot must pass
   its own admission checks. Moving live register values, pointers
   and stack bytes between native frames remains open.
   For a returning warning, the [site proof](../../formal/Instances/EBPFOS/SafeWarnings.lean)
   requires a direct, permitted call with one constant 32-bit site number.
   It binds the original no-message record to the entry, owner, instruction,
   context and successor. The ordinal counts every 12-byte slot from the
   start of the linked table. With a fixed grant, inserting records at the
   front invalidates the old number even if it still lies in the table.
   Across serialized updates, a mark by any entry sharing the site
   suppresses another report until the next full clear. Neither operation
   changes the taint code. A successful worker take requires a request
   that observed a clear once bit since the previous take of that site.
   For entry grants, `Deferred.published_take` traces the request to a
   checked version with matching requested and published entries.
   This assumes complete call attribution and fixed image and boot grants.
   A bit behind the worker's cursor needs another queued pass or
   a scheduling request still to be submitted. Once submissions finish
   and requests stop, the remaining scan and at most one further pass
   take each pending ordinal exactly once, assuming worker progress.
   A take can still result in a suppressed report.
   For a normal return, `Deferred.returning_request` derives the
   constant from the reached call under the resolved root. Both the
   entry grant and ordinary program permission are required. The
   successor preserves the checked stack and resource state
   independently of later reporting. The [lowering experiment](../../experiments/v-verifier/resumable-warnings/analysis.md)
   supplies candidate numbers. Resident authorization, the actual reporting
   effects and their write footprint remain separate obligations.
   The [scoped rule proof](../../formal/Instances/EBPFOS/RuleSelection.lean)
   checks ownership across all prepared versions, including inactive
   ones. Replacing only the selector preserves the entry checks. An
   update racing group removal can change the retained program only
   if it publishes first. Both orders remove the same links. Explicit
   rollback releases only one link's reservations. A new selection
   for a released target can come only from a new binding. Work
   already holding a provider relies on its original verified body.
   Across serialized operations on one descriptor, each installed
   program and each removed link advances the epoch once. Restoring
   the original program does not restore its earlier epoch.
   With fixed task context and selector results, the ordered choices
   in a disjoint subtree stay unchanged. Reading a rule after reopening
   requires the rule type on both queries. An entry retains its member
   order given a complete, consistent enumeration.
2. **Drive core hot-path subsystems to full-path `verified` execution.**
   Focus generic, upstreamable compiler and verifier failure-class fixes
   (never function-by-function workarounds) on high-value hot paths -- VFS /
   `ext4`, TCP / socket, and scheduler fast paths -- to demonstrate complete
   end-to-end verified execution scopes with zero `trusted` callees.

## Track C (P2): Incremental developer workflow, MCP/CLI loop, and CI/benchmark discipline

1. **Fast incremental component workflow without full-kernel LTO rebuilds.**
   Make `ebpfos component build -> publish --safe -> list -> rollback` and
   `ebpfos mcp` (issue #1) run in seconds against a pre-built base image and
   BTF headers, backed by repeatable host and KVM end-to-end tests.
2. **Open-source PR, CI, and performance-regression standards.**
   - Every change lands via a focused, single-responsibility feature-branch
     PR against `main` (and `ebpfos/v7.1.8` in `eunomia-bpf/ebpfos-linux`).
   - Every PR documents problem statement, necessity, `prod / test / doc`
     line deltas, exact host/KVM validation commands, and hot-path
     performance impact (`main` vs. PR, zero overhead added to ordinary
     call paths).
   - Keep host CI, Lean formal CI, and KVM verification green, cancelling
     superseded workflow runs cleanly.
