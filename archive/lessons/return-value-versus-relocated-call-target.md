# A return value did not identify the relocated callee

A function can produce the expected value while executing from the wrong code address when both copies implement the same operation. The September placement reports treated a threaded return value as evidence that every internal call was rebound. The fixture supports an execution/effect observation, but that value alone does not identify the callee's address. This is an inferred measurement limitation, not a newly observed wrong relocation. [Original claim](https://github.com/eunomia-bpf/ebpfos/commit/4e58ccf1c5d6448ff116e0f42514b09a8b7cd344), [fixture](https://github.com/eunomia-bpf/ebpfos/blob/7f6b290abd5df57e446d3f2060aebdff319ca1d3/tests/upstream-jit-relocations/make_request.py).

## What happened

On 2026-09-20 [4e58ccf1](https://github.com/eunomia-bpf/ebpfos/commit/4e58ccf1c5d6448ff116e0f42514b09a8b7cd344) reported a two-function placed program returning 1, and stated that a call to the old image could not produce it. [7f6b290a](https://github.com/eunomia-bpf/ebpfos/commit/7f6b290abd5df57e446d3f2060aebdff319ca1d3) extended the same argument to forests of 256, 1,025 and 1,461 functions returning 255, 1,024 and 1,460. Historical raw: `results/jit-publish-split-kvm-20260920/` and `results/jit-publish-forest{255,1024,1460}-kvm-20260920/`. These reports concern modified-kernel synthetic controls, not the rejected Linux closure.

The whole [request builder](https://github.com/eunomia-bpf/ebpfos/blob/7f6b290abd5df57e446d3f2060aebdff319ca1d3/tests/upstream-jit-relocations/make_request.py) makes each subprogram copy its input to R0, add one and return. Main threads that scalar through the calls. The whole pinned [placement implementation](https://github.com/eunomia-bpf/ebpfos-linux/blob/e90780b4613b2dbacbf9f1a940db79cc2c4d9c41/kernel/ebpfos/jit_place.c) keeps a reference to the original program, copies its text, adjusts recorded internal-call displacements, temporarily switches program entries/fault tables, runs the placed entry and restores the originals. It does not free the original text before that run. Inference: a hypothetical call redirected to an original subprogram's entry would still add one to the supplied scalar, so the returned count would remain unchanged. This review executes no such mutation and claims no actual missed rebinding.

## Root cause

The observation distinguishes a missing increment from a performed increment, but not two same-behavior implementations. The source's relocation mapping and the returned value provide different evidence. Inference: an effect assertion was promoted to an address-selection assertion. [Claim and control](https://github.com/eunomia-bpf/ebpfos/commit/7f6b290abd5df57e446d3f2060aebdff319ca1d3), [retained originals and relocation mapping](https://github.com/eunomia-bpf/ebpfos-linux/blob/e90780b4613b2dbacbf9f1a940db79cc2c4d9c41/kernel/ebpfos/jit_place.c).

## Options and trade-offs

The scalar chain is cheap and checks that the tested calls contribute their results. Inspecting final call displacements and their mapped destinations adds loader/compiler analysis and distinguishes old from new targets without changing program semantics. A bounded execution control that independently observes the entered code address can test that distinction, at instrumentation effort; neither control is performed here. Making the two bodies return different values would detect selection but no longer test identical copies' equivalence. Reclaiming old text merely to force a faulty call to crash risks the very lifetime violation the runtime must prevent. Today's compiler/runtime needs faithful calls and quiescent retirement; no private JIT/code-cache mechanism is reinstated, and no Linux throughput claim follows. [Design P4–P6 and Safety](../../docs/design.md), [CONTRIBUTING.md](../../CONTRIBUTING.md), [separate observed retirement failures](jit-placement-concurrent-lifetime.md).

## Decision and rule location

The historical code contains the rebinding implementation; this lesson bounds the report's claim about what its return-value oracle detects. The absence of an address-discriminating mutation remains historically open in the cited controls. [Design Measurement and Safety](../../docs/design.md) owns separate behavior and whole-call-version evidence; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest execution claims and excludes the retired placement/cache route.

## Notice it early

Before claiming a value proves target selection, ask whether the previous callee, a duplicate body or another same-behavior target could produce it. Inspect the final bound destination separately from the value/effect result. This proposed discriminating check addresses the concrete report overclaim and supplies no new admission gate. [Original fixture and claim](https://github.com/eunomia-bpf/ebpfos/commit/7f6b290abd5df57e446d3f2060aebdff319ca1d3).
