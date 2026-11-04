# A void subprogram left a stack pointer in the return register

## What happened

The [NMI faulting-read prototype](../../experiments/proto/archive/native-abi/nmi-faulting-read/README.md)
first compiled a void C++ callee that received pointers to caller locals,
checked volatile words and updated a caller-owned answer. Clang 18.1.3 emitted
its exit while BPF R0 still held the caller's local-array pointer. Stock Linux
7.1.8 #63 rejected `cannot return stack pointer to the caller` after 347
processed instructions, with the normal 1,000,000 work limit. The program was
never attached or executed. Raw:
`results/proto-nmi-faulting-read-20261011-01/typed/verifier.log.gz` and the
adjacent compressed object/IR/disassembly; [attempts and admission CSVs](../../experiments/proto/archive/native-abi/nmi-faulting-read/analysis.md).

The fixture's callee now returns its scalar local-check error count, which its
caller consumes. That emitted return passes stock verification: 780 processed
instructions and 40 states for the typed reader. The final separate KVM guests
execute 2,560 typed and 2,560 helper NMI calls, with zero checked local/context
errors. Raw: `results/proto-nmi-faulting-read-20261011-03/`. A separate controller
map-selection mistake stopped the intervening attempt before attachment.

## Root cause

A source-level void return does not supply a verifier-safe value for the BPF
return register. In this emitted function, a scratch use of R0 as a pointer to
caller stack storage survived to EXIT. The stock verifier still checks that
return state. This is a measured instruction-state rejection, not evidence
that all void functions or all caller-local arguments reject.

## Options and trade-offs

An explicit, consumed scalar result suits this fixture because the callee
already computes a useful count. Inlining can remove a call boundary but
changes verifier work and code size. A product compiler could explicitly
initialize unused return registers at the relevant ABI boundary; that needs
source/ABI analysis and independent measurement. This prototype implemented
only the useful scalar result and measured no isolated cost comparison.
Deleting the pointer check or changing verifier semantics is not a solution.

## Decision and rule location

[Design Compilation](../../docs/design.md) requires compiler output accepted by stock
verification; [AGENTS.md](../../AGENTS.md#safety-invariant) preserves its checks.
The change stays in the prototype. No product lowering rule was added.

## Notice it early

Inspect R0's verified type at every emitted subprogram exit, including void
functions, instead of assuming the source return type initializes it. Keep
successful compilation, stock admission, attachment and execution separate.

## Related lessons

[BPF call ABI](bpf-call-abi.md), [private subprogram frames](private-stack-subprogram-nmi.md),
[native aggregate results](native-sret-is-still-an-aggregate-result.md).
