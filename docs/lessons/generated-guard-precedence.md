# Operator precedence made a register guard reject every normal opcode

A generated predicate can look like a list of valid opcode cases while its final condition applies to only the last case. Positive cases are needed as well as invalid-instruction controls.

## What happened

On 2026-09-20 [commit 5d13a1e7](https://github.com/eunomia-bpf/ebpfos/commit/5d13a1e7) found the retired successor verifier emitting code==A || code==B || code==C && destination==10. C precedence limited the R10 condition to the last opcode; legitimate LDDW to R1 failed at offset zero. The corrected host diagnostic accepted the affected recorded section jobs and still rejected a write to R10. It did not execute the Linux workload in KVM; .text retained a separate -21 failure.

## Root cause

The generator omitted parentheses around the opcode disjunction. This was a private-validator implementation defect, not a stock BPF verifier rejection.

## Options and trade-offs

Parentheses repair this expression at tiny effort. Continuing to duplicate stock instruction validation creates ongoing semantic maintenance and is forbidden today. Compiling the unchanged Linux verifier with generic LLVM passes preserves its actual semantics but requires substantial closure work. Host replay tests diagnose the predicate; they establish neither stock admission nor runtime performance.

## Decision and rule location

[AGENTS.md safety invariant](../../AGENTS.md) prohibits the private verifier; [design P1/P2/P8](../design.md) requires compiled upstream verifier/JIT code. The old guard bug was repaired before that engine was retired.

## Notice it early

Test each listed opcode with a valid destination and the prohibited destination. Inspect the emitted C expression, not only the generator’s intended condition.
