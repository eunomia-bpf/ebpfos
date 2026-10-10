# A compiled unit was bound against another image's contract

A compiled unit's entry identities and placement information must describe the same source image as the contract selecting its roles. A missing entry can be the visible symptom of mixing two valid but incompatible builds. [Observed mismatch and repair](https://github.com/eunomia-bpf/ebpfos/commit/08c95cfa4036a19a2cb1f332c33c1f75fdee8ddd).

## What happened

On 2026-09-24 at 19:59 UTC, [08c95cfa](https://github.com/eunomia-bpf/ebpfos/commit/08c95cfa4036a19a2cb1f332c33c1f75fdee8ddd) records a retained role-chain attempt stopping at “designated role has no entry in this unit.” The unit came from successor image b8cca339, while the contract came from d62ff400. The commit names no raw results directory. Its reported retained-artifact checks produced a diagnostic naming both images and left a coherent unit step unchanged; those are attributed host observations, not a stock load or KVM execution recovered here.

The complete patch added comparisons in request derivation and in the binder reading the manifest's actual placement base. Its two committed subprocess fixtures require rejection of different recorded images, including the diagnostic and absence of derivation output. They use synthetic zero-byte instruction storage, so they test orchestration refusal rather than program legality. Missing recorded image fields still bypass the comparison. [Whole source and fixture patch](https://github.com/eunomia-bpf/ebpfos/commit/08c95cfa4036a19a2cb1f332c33c1f75fdee8ddd).

## Root cause

The whole era-end [binder](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/scripts/bind-successor-role-artifacts.py) and [request derivation script](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/scripts/derive-successor-role-requests.py) retain these optional-field comparisons. This confirms the inferred coverage limit at the era boundary, without claiming that absent fields actually caused a wrong placement.

Both stages accepted independently supplied artifacts without establishing the relation between the unit's originating image, the role contract and the manifest supplying the address base. The commit's overlapping-identity case is conditional: a common identity could conceal the mismatch. No silent wrong-image placement is reported as executed. Inference from the patch: its optional-field bypass also means the added comparison was not a complete guarantee for older inputs. [Repair and stated failure mechanism](https://github.com/eunomia-bpf/ebpfos/commit/08c95cfa4036a19a2cb1f332c33c1f75fdee8ddd).

## Options and trade-offs

Waiting for a missing-role error is cheap but does not explain the real build mismatch and may miss overlapping entries. Binding compiled symbols, layouts and placement against their actual selected inputs costs linker/orchestration effort and protects a concrete observed bug. Requiring an unrelated digest or blanket provenance inventory would add policy without proving the needed relation. The historical comparison measured no verification or runtime cost and did not establish Linux equivalence. [Observed mismatch and fixtures](https://github.com/eunomia-bpf/ebpfos/commit/08c95cfa4036a19a2cb1f332c33c1f75fdee8ddd), [AGENTS.md check hygiene](../../AGENTS.md).

Today's C++ compilation/linking must preserve actual typed exports and shared layouts, then submit the complete program to stock checking. That requires more compiler work than matching a historical label, but fits source fidelity and avoids mixing closures. The retired successor-image binder and its placement cache are not product options. No hash comparison grants pointer authority, closes a missing callee or measures performance. [Design Compilation, Loading/linking and Not part of the design](../design.md).

## Decision and rule location

The recorded wrong-image inputs were refused at both historical consumers. The optional-input gap is explicitly inferred and remains historically **open**; the route is retired. Current linking rules live in [design.md](../design.md), and checks must protect a real property under [AGENTS.md](../../AGENTS.md).

## Notice it early

Compare the compiled unit's actual originating input with the contract and address/layout information used at binding. A useful proposed control gives two different images an overlapping entry name; it must still expose the mismatch. Check missing source fields separately, and distinguish the retained host diagnostic from a loaded or executed kernel. This lane ran no such control. [Historical mismatch and limited fixtures](https://github.com/eunomia-bpf/ebpfos/commit/08c95cfa4036a19a2cb1f332c33c1f75fdee8ddd).
