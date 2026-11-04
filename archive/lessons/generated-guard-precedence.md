# Operator precedence made a register guard reject every normal opcode

A generated predicate can look like a list of valid opcode cases while its final condition applies to only the last case. Positive cases are needed as well as invalid-instruction controls.

## What happened

On 2026-09-20 [commit 5d13a1e7](https://github.com/eunomia-bpf/ebpfos/commit/5d13a1e7) found the retired successor verifier emitting code==A || code==B || code==C && destination==10. C precedence limited the R10 condition to the last opcode; legitimate LDDW to R1 failed at offset zero. The corrected host diagnostic accepted the affected recorded section jobs and still rejected a write to R10. It did not execute the Linux workload in KVM; .text retained a separate -21 failure.

The [complete September 20 repair](https://github.com/eunomia-bpf/ebpfos/commit/5d13a1e73128cb1d2445c48888be5a6033ce9b29) body describes a **host** comparison that compiled the generated C with Clang and drove each recorded verifier job in `.build/selfhost-successor-runtime-snapshot-65ff`. The first `.cpuidle.text` instruction was code `0x18`, destination 1: LDDW into R1. The old guard returned -22 at offset zero although the predicate was intended to prohibit writing R10. The body reports `.cpuidle.text`, `.exit.text`, `.noinstr.text`, `.ref.text`, `.sched.text`, `.softirqentry.text`, `.spinlock.text` and the grouped `.text.ebpfos.*`/`.text.unlikely`/`.init.text` jobs changing from -22 to zero; `.text` changed from -22 to a separate -21. These are attributed job outcomes, not independently recovered complete host logs or a KVM replay.

The same body reports the negative control `mov64 r10, r1` (first bytes `bf 1a`) still returning -22 and says the recorded jobs contain no R10 writes. The complete one-file patch wraps the generated opcode disjunction in parentheses; it adds no committed test file. Source reasoning: before the repair, all listed opcodes except the last satisfy the guard irrespective of destination. The final opcode already had the destination condition, so “every legitimate program” in the headline overstates what this expression alone establishes. Positive jobs and the negative control are scoped to this retired verifier implementation. [complete September 20 repair](https://github.com/eunomia-bpf/ebpfos/commit/5d13a1e73128cb1d2445c48888be5a6033ce9b29).

## Root cause

The generator omitted parentheses around the opcode disjunction. C parses each earlier opcode comparison as an independent sufficient reason to reject; only the last comparison is combined with the destination test. This was a private-validator implementation defect, distinct from the stock BPF verifier's admission rules. [complete September 20 repair](https://github.com/eunomia-bpf/ebpfos/commit/5d13a1e73128cb1d2445c48888be5a6033ce9b29).

## Options and trade-offs

Parentheses repair this expression at tiny effort. Continuing to duplicate stock instruction validation creates ongoing semantic maintenance and is forbidden today. Compiling the unchanged Linux verifier with generic LLVM passes preserves its actual semantics but requires substantial closure work. Host replay tests diagnose the predicate; they establish neither stock admission nor runtime performance. [complete September 20 repair](https://github.com/eunomia-bpf/ebpfos/commit/5d13a1e73128cb1d2445c48888be5a6033ce9b29), [Design Compilation/Verification and P4](../../docs/design.md).

## Decision and rule location

[AGENTS.md safety invariant](../../AGENTS.md) prohibits the private verifier; [design P1/P2/P8](../../docs/design.md) requires compiled upstream verifier/JIT code. The old guard bug was repaired before that engine was retired. The local expression problem is closed; complete stock-admitted kernel closure remains **open** in [implementation.md](../../docs/implementation.md), and the separate `.text` -21 is not diagnosed or repaired by this commit. [complete September 20 repair](https://github.com/eunomia-bpf/ebpfos/commit/5d13a1e73128cb1d2445c48888be5a6033ce9b29).

## Notice it early

Test each listed opcode with a valid destination and the prohibited destination. Inspect the emitted C expression, not only the generator’s intended condition. Exercise more than the last item in an OR list, retain a valid-destination control and an R10 control, and report failures remaining after the first blocker is removed. [complete September 20 repair](https://github.com/eunomia-bpf/ebpfos/commit/5d13a1e73128cb1d2445c48888be5a6033ce9b29).
