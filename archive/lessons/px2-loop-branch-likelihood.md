# Retained likelihood weights did not change this BPF loop

Source likelihood hints can survive optimization without changing the instructions the BPF verifier receives. Treating retained metadata as a code-layout or admission improvement confuses a compiler input with its measured output.

## What happened

On 2026-10-10 [34bd2b54](https://github.com/eunomia-bpf/ebpfos/commit/34bd2b54) recorded the following negative control.

[Prototype](../../experiments/proto/archive/loops/loop-branch-likelihood/analysis.md), raw
`results/proto-loop-branch-likelihood-20261010/`, LLVM 18.1.3/O2/BPF v3 and
stock Linux 7.1.8 #10 in one-vCPU KVM. Twelve small programs, no product
compiler change or WK admission credit.

No hint, likely continuation and unlikely continuation of an explicitly
bounded countdown produced identical caller bytes before relocation and
callee bytes within every mask/linkage combination. Static/global callee
pairs also matched; loaded callee bytes equaled emitted. Each program kept
71 BPF slots, a nine-slot callee and 372 JIT bytes, including the conditional
zero exit and unconditional backedge. All loaded and matched 49,152 native
cases in KVM. Verification statistics were identical across hints:
ascending static 509 processed instructions, 24 total/20 peak states,
maximum five states/instruction; descending static 480, 20/17, maximum four;
globals 442, 14/14, maximum four. All six named globals verified independently.

The hints had not disappeared from optimized IR: likely-continuation
branch weights were `(1,127)` at entry and `(127,255873)` inside the loop;
unlikely weights were `(1999,1)` and `(1,0)`. These zero-count branch tests
take the true successor to exit and false successor to enter/continue.
Each unlikely fixture matched 2,992 cases with count greater than one.
The zero-weight continuation remained in the emitted and executed operation.

## Root cause

The proposed improvement was inferred from branch metadata before comparing the actual caller/callee bytes. For these forms, optimized IR retained different weights while LLVM emitted the same BPF branches. The source observations above establish output equality, not the reason LLVM chose that layout. The separate [zero-weight lesson](zero-weight-not-unreachable.md) covers the semantic danger of interpreting frequency as reachability.

## Options and trade-offs

Leaving the source hint in place preserves Linux semantics and costs little, but grants no measured stock-verifier improvement here. Trying different generic loop forms requires semantic controls and emitted-code comparison; pairing can reduce proof work while increasing code size. Forcing a branch layout from its hint adds compiler effort and may help or hurt a particular target, so neither frequency metadata nor this negative control supports a universal choice. Removing a reachable edge would change source behavior. [Design P2/P3/P4 and Measurement](../../docs/design.md) require faithful compilation and actual stock verdicts; cycles and verification time were not measured.

## Decision and rule location

This remains a diagnostic, with no product lowering rule or whole-image credit. [Design Measurement](../../docs/design.md) and [CONTRIBUTING.md](../../CONTRIBUTING.md) own honest executed scope; the prototype and its adjacent CSV retain output and verifier comparisons. Branch weights do not supply termination bounds.

## Notice it early

Compare optimized IR, emitted caller/callee instructions and loaded instructions before explaining a verifier count. Keep no-hint controls with both mask orders and static/global linkage. If bytes and measured work are identical, report that negative result before proposing a compiler change.

## Related lessons

[Zero weight is not unreachable](zero-weight-not-unreachable.md), [paired recurrence steps](px2-loop-pairing.md), [counter direction](px2-loop-counter-direction.md), [zero-gain probes](zero-gain-probes.md).
