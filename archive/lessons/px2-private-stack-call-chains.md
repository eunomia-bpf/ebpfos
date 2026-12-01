# Stock call-chain stack limits depended on private-stack eligibility

Per-function stack size alone does not describe a chain’s admission limit, and a universal combined-512 assumption can also be wrong. The stock verifier’s private-stack eligibility depends on the real entry type and visible call shape, including possible tail calls.

## What happened

On 2026-10-10 [145c193a](https://github.com/eunomia-bpf/ebpfos/commit/145c193a) loaded six raw syscall-tracepoint controls with Clang 18/BPF v3 against unchanged stock `2d3e88d9f` in KVM. Two reachable 320-byte frames admitted without a tail-call branch; the same chain with a visible possible tail call rejected as combined 640 bytes. Two 256-byte frames with that branch still loaded. [The report](../experiments/proto/archive/performance/call-chain-stack/README.md) and `results/proto-call-chain-stack-tail-control-20261010/` retain named accepted globals, stack metadata and the terminal rejection.

The program-array map was empty, but verification still accounted for the possible call. No fixture was attached or executed. This workstream did not repeat the loads.

The later [live-value prototype](../../experiments/proto/archive/performance/call-live-values/analysis.md)
executed spill-heavy callers and exported their exact stock JIT text. Its
16/48-byte BPF frames used task-stack storage; the 120-byte frame selected
private storage through a per-CPU `%r9` pointer. The JIT added
`push %r9; call; pop %r9` around each direct call to preserve that pointer.
Thus private-stack eligibility also changes machine code and call costs,
including stack traffic not present in LLVM's BPF frame metadata. Raw:
`results/proto-call-live-values-shared-20261010/`. This measures the complete
fixture, not the isolated price of switching stack modes.

## Root cause

Adaptive private stacks retained the per-frame 512-byte limit for eligible programs; tail-call presence disabled that mode and exposed the combined-stack constraint. The report identifies stock `bpf_enable_priv_stack` and `check_max_stack_depth_subprog` as the relevant paths.

## Options and trade-offs

Applying one guessed combined limit is cheap but misclassifies real stock behavior. Modeling actual program type, reachable frames and call shape costs analysis and preserves the unchanged verifier contract. Deleting a source tail call to gain eligibility would change semantics; any alternative generic lowering must independently preserve it. P3/P4 require stock acceptance of visible real calls. Private-stack runtime costs were not measured by load-only fixtures, and this is not a Linux closure admission gain.

## Decision and rule location

[Design Verification/P3/P4](../../docs/design.md) and [CONTRIBUTING.md](../../CONTRIBUTING.md) own unchanged admission and faithful source calls. The control corrects measurement assumptions, not verifier limits.

## Notice it early

Measure emitted reachable frames and test the same chain with and without a visible tail-call path under the actual entry type; retain the terminal stack verdict.

## Related lessons

[px2 stack diagnostic boundary](px2-stack-diagnostic-boundary.md), [bpf call abi](bpf-call-abi.md), [privileged stack reads](privileged-stack-reads.md).

## Compiled runtime publication frames, 2026-10-14

The [resumable BusyBox runtime check/CSVs](../archive/experiments/rt-component-runtime/native-entry/stepped-analysis.md)
reaches a real combined-frame refusal in
`results/rt-stepped-publication-20261014-02/`: three reachable calls total
624 bytes. LLVM inlined the single-entry update's `union bpf_attr` into the
synchronous wrapper, whose failure path then called recovery with its own
attribute storage. Keeping that step as a C subprogram prevents the wrapper
from retaining this allocation across recovery. The actual rebuilt manager
admits at 4,964 processed instructions under the unchanged limit. Every call
and argument remains visible; neither frame limits nor private-stack
eligibility are changed. The fresh synchronous API regression is separate
from the new re-entry interface's execution.
