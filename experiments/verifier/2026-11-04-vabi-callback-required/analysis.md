# Mandatory callback input protocol

## Generic repair

An exact, nonescaping source callback formal with a call that dominates every normal return supplies a checked non-NULL input requirement. The shared BTF non-NULL descriptor now accepts that source proof and the final production backend invokes it. NULL observations, escapes, casts, optional calls, vararg call sites, address-space qualifiers and data pointees retain their existing treatment.

The rule inspects original source debug/BTF types and actual call uses; it has no function-name cases or hand-authored annotations. It uses the existing descriptor emitter and existing direct-call callback checker. It adds no LLVM nonnull assumption, target set, accessible memory, reference, trust, lifetime or Native-effect guarantee. Derived requirements cannot seed later source inference. No executable instruction or ordinary-path check is added, no typed-store rule changes, and no rejection moves to Native.

This is partial C: callback input protocols for own-body indirect calls and their direct BPF callers. It does not close erased mutable slots, registrations or deeper callee chains. Existing Native-effect and pointer/ownership work remains with its owners. Pending shared kernel work was inspected; its scalar-global/bounded-read and diagnostic-contract changes are outside this callback requirement and are excluded.

## E9 first

Both current paired production frontend snapshots emit all 271 configured roots in the unchanged 250 sample plus 25 targets; four targets are absent. All objects are byte-for-byte identical between frontend arms, so E9 reuses common prepared objects and still performs both sets of 271 loads.

| E9 sample | Before | After |
| --- | ---: | ---: |
| Verified | 3/250 | 3/250 |
| Direct callx target refusal | 7 | 7 |

Newly verified: 0; no losses. The seven traceiter slot failures remain. Both arms have 211 trusted sample roots and 36 unchanged binding/pipeline failures; 21 additional targets are trusted. No conditional freeze-scope percentage is claimed. A missing empty stderr file stopped collection after the last successful batch; collection was repaired without repeating its loads.

## Whole callback cohort

After E9 completed, replay all 310 roots from the existing fixed callback cohort: 212 originally unsized callback arguments and 98 original callx failures. Both arms use identical frozen lowered Native49 inputs, providers, common E9 kernel and production tooling; only the callback-description invocation changes between captured frontend snapshots. The kernel retains E9's custom BTF build route. No new kernel or whole-image build runs.

| Outcome | Before | After |
| --- | ---: | ---: |
| Callx target refusals | 96 | 93 |
| Verified | 7 | 7 |
| Trusted | 268 | 268 |
| Binding/pipeline failures | 35 | 35 |
| Native | 0 | 0 |

**Newly verified: 0/310; lost verified: 0.** All 620 canonical attempts have receipts; 275 roots have paired normal tier verdicts. The same 35 binding/pipeline outcomes stay explicit and receive no admission credit. This is a controlled callback replay, not a fresh Native49/AOT51 M2 share or whole-image preservation proof.

Four objects gain a callback-formal non-NULL requirement automatically: filemap_read_folio, ns_get_path_cb, open_related_ns and pci_for_each_dma_alias. All 310 emitted executable sections are identical; 306 entire objects are identical. Three deciding target refusals clear:

| Root | Actual next rejection |
| --- | --- |
| filemap_read_folio | R1 must be referenced or trusted |
| ns_get_path_cb | Possibly NULL pointer passed to trusted arg0 |
| open_related_ns | R1 must be referenced or trusted |

The diagnostic classifier records two ownership failures and one pointer-provenance failure. Earlier Native-contract messages in the logs are retained; counts use the deciding diagnostic. Native-call-contract outcomes stay at 116. pci_for_each_dma_alias still fails the pre-existing Native contract for pci_real_dma_dev and receives no cleared-root credit. The earlier narrative called it a residual callx failure; the committed before/after CSV already records the Native-call contract correctly.

## Focused validation and limits

The existing host helper passes 26 controls, including the ten new mandatory/optional, NULL-sensitive, escaping, cast, vararg, data-pointer, qualified, bundle and multiple-return cases. It checks preserved instructions, no LLVM nonnull attribute, idempotence and isolation from source inference. No host test item is added.

The paired real KVM item passes eight load-only controls: accepted controls change 1 -> 2/4. A real Native symbol at the mandatory callback interface now verifies; optional NULL still verifies; mandatory NULL and data-pointer casts still reject at the ordinary caller check. Nothing is attached or executed by this fixture. Its first IPO-folded attempt exercised no indirect callback and receives no credit; the corrected fixture preserves real source calls.

Both frontend binaries share captured source drafts, archived preprocessing and the same retained modified LLVM backend. Kernel/provider/input identities are fixed across arms, but this common E9 kernel is a retained snapshot rather than a new current-main image. No claims are made for untested signatures, missing source evidence, complete callback effects or Native publication.

## Next and cleanup

Stay on C because the target refusal count fell. Next is the remaining direct target/registration protocol, including the seven erased traceiter slots. The pci_real_dma_dev Native contract remains with VERIFY. Preserve the successor pointer/ownership checks and do not follow deeper callback target chains.

Reclaimed **24010752 allocated bytes** of completed owned preprocessing, unit tools, guest and cache scratch after checking live process references. No other workstream's scratch or queued inputs were removed. Frozen lowered inputs, frontend binaries, preprocessing archives, prepared objects, recipes and raw receipts remain; no prior-turn cleanup is counted again.
