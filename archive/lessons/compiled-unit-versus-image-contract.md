# A compiled unit was bound against another image's contract

A compiled unit's entry identities and placement information must describe the same source image as the contract selecting its roles. A missing entry can be the visible symptom of mixing two valid but incompatible builds. [Observed mismatch and repair](https://github.com/eunomia-bpf/ebpfos/commit/08c95cfa4036a19a2cb1f332c33c1f75fdee8ddd).

## What happened

An earlier source repair that day, at 17:52 UTC, [a2004ff9](https://github.com/eunomia-bpf/ebpfos/commit/a2004ff92058bf9d11f6d06a78c58b2264f256a8), moved entry-selection checks before program packing. After loading ordinary, assembly and KOperation symbols, it refuses simultaneous explicit-contract and identity-derived selection, and refuses a selected identity with no named symbol aliases. The old code made those checks only after packing, or reached the later ABI-profile check with an empty alias set. The new early missing-alias diagnostic still says “LLVM ABI is ambiguous”; later profile-shape agreement remains checked after packing. The complete one-file patch adds no test or results directory and reports no wasted-time measurement or guest failure. Inference: this avoids expensive work on already-invalid selection without proving that a present alias belongs to the intended image.

On 2026-09-24 at 19:59 UTC, [08c95cfa](https://github.com/eunomia-bpf/ebpfos/commit/08c95cfa4036a19a2cb1f332c33c1f75fdee8ddd) records a retained role-chain attempt stopping at “designated role has no entry in this unit.” The unit came from successor image b8cca339, while the contract came from d62ff400. The commit names no raw results directory. Its reported retained-artifact checks produced a diagnostic naming both images and left a coherent unit step unchanged; those are attributed host observations, not a stock load or KVM execution recovered here.

The complete patch added comparisons in request derivation and in the binder reading the manifest's actual placement base. Its two committed subprocess fixtures require rejection of different recorded images, including the diagnostic and absence of derivation output. They use synthetic zero-byte instruction storage, so they test orchestration refusal rather than program legality. Missing recorded image fields still bypass the comparison. [Whole source and fixture patch](https://github.com/eunomia-bpf/ebpfos/commit/08c95cfa4036a19a2cb1f332c33c1f75fdee8ddd).

## Root cause

The whole era-end [binder](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/scripts/bind-successor-role-artifacts.py) and [request derivation script](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/scripts/derive-successor-role-requests.py) retain these optional-field comparisons. This confirms the inferred coverage limit at the era boundary, without claiming that absent fields actually caused a wrong placement.

Both stages accepted independently supplied artifacts without establishing the relation between the unit's originating image, the role contract and the manifest supplying the address base. The commit's overlapping-identity case is conditional: a common identity could conceal the mismatch. No silent wrong-image placement is reported as executed. Inference from the patch: its optional-field bypass also means the added comparison was not a complete guarantee for older inputs. [Repair and stated failure mechanism](https://github.com/eunomia-bpf/ebpfos/commit/08c95cfa4036a19a2cb1f332c33c1f75fdee8ddd).

## Options and trade-offs

Rejecting a missing selected symbol before packing costs a small lookup and gives an earlier compiler-input failure; postponing it wastes possible packing effort and can obscure the missing-name cause behind an ABI diagnostic. Existence alone does not establish actual ABI shape or compatible originating input, so the later type/closure checks still matter. This source-order repair changes neither the selected Linux operation nor stock admission, and establishes no measured performance benefit. Today's C++ pipeline can diagnose missing entry symbols at the earliest stage with those facts, without restoring the old image generator. [Early checks and retained later profile check](https://github.com/eunomia-bpf/ebpfos/commit/a2004ff92058bf9d11f6d06a78c58b2264f256a8), [design Compilation and Loading/linking](../../docs/design.md).

Waiting for a missing-role error is cheap but does not explain the real build mismatch and may miss overlapping entries. Binding compiled symbols, layouts and placement against their actual selected inputs costs linker/orchestration effort and protects a concrete observed bug. Requiring an unrelated digest or blanket provenance inventory would add policy without proving the needed relation. The historical comparison measured no verification or runtime cost and did not establish Linux equivalence. [Observed mismatch and fixtures](https://github.com/eunomia-bpf/ebpfos/commit/08c95cfa4036a19a2cb1f332c33c1f75fdee8ddd), [CONTRIBUTING.md](../../CONTRIBUTING.md).

Today's C++ compilation/linking must preserve actual typed exports and shared layouts, then submit the complete program to stock checking. That requires more compiler work than matching a historical label, but fits source fidelity and avoids mixing closures. The retired successor-image binder and its placement cache are not product options. No hash comparison grants pointer authority, closes a missing callee or measures performance. [Design Compilation, Loading/linking and Not part of the design](../../docs/design.md).

## Decision and rule location

The recorded wrong-image inputs were refused at both historical consumers. The optional-input gap is explicitly inferred and remains historically **open**; the route is retired. Current linking rules live in [design.md](../../docs/design.md), and checks must protect a real property under [CONTRIBUTING.md](../../CONTRIBUTING.md).

## Notice it early

For an entry-selection failure, distinguish a missing symbol alias, incompatible ABI profiles and a wrong originating closure. A proposed missing-identity control should fail before packing; a present alias with incompatible profiles still needs the later check. The historical diagnostic uses one ambiguity label for different causes, so inspect the actual selection inputs rather than interpreting that label as a verifier rejection. This audit ran neither control. [Source ordering](https://github.com/eunomia-bpf/ebpfos/commit/a2004ff92058bf9d11f6d06a78c58b2264f256a8).

Compare the compiled unit's actual originating input with the contract and address/layout information used at binding. A useful proposed control gives two different images an overlapping entry name; it must still expose the mismatch. Check missing source fields separately, and distinguish the retained host diagnostic from a loaded or executed kernel. This workstream ran no such control. [Historical mismatch and limited fixtures](https://github.com/eunomia-bpf/ebpfos/commit/08c95cfa4036a19a2cb1f332c33c1f75fdee8ddd).


## RT source-list recurrence (2026-10-18)

The [file/pipe arrivals](../../experiments/rt-live/file-arrivals-analysis.md)
retain the initial failures and their correction. Retained inline KOperation IDs referred to a source image; populating the current binding table before relocating the old uses made19 complete loads stop before verification. The common source front end now invokes the existing typed image linker with the actual source BTF before lowering. All19 loads admit afterward;16 later entry checks still refuse. Numeric equality of an ID across images did not preserve its operation identity. No instruction semantics or verifier checks were relaxed.


The [October19 entry-slot replay/CSVs](../archive/experiments/u-imports/entry-sites-20261019/analysis.md) repeats this at an actual numeric BTF binding:all8 older terminal units refuse with “instruction disagrees with source binding” against the rebuilt image. Reusing those already-lowered units cannot repair their original IDs. The existing shared source pipeline relocates each retained original input against its source image before lowering;all8 then admit and link with9 new entries,17→0→17→0. Preserve this ordering and the strict binding comparison;no extra identity gate or trusted pointer is needed.
