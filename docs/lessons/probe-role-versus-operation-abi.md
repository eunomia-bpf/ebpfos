# The idle probe was required to have the state-load ABI

Two machine operations used by one boot probe can have different calling conventions. The donor contract demanded the state portal's per-CPU-load ABI from the idle portal too, rejecting valid direct-operation metadata. A slow-path refusal was then misread as the policy of the whole dispatcher. [September 20 correction](https://github.com/eunomia-bpf/ebpfos/commit/32b99aa169b9733f24c55873a3ea88f0ccd477ba).

## What happened

On 2026-09-20 [32b99aa1](https://github.com/eunomia-bpf/ebpfos/commit/32b99aa169b9733f24c55873a3ea88f0ccd477ba) reports four runtime inputs failing the same one of fifteen probe clauses. The state operation genuinely used GS-relative load metadata, while the operation reached on the idle path was `xchgl` with direct ABI value zero; the contract required load64 value one for both. The complete two-file patch keeps the state-specific requirement and changes the idle requirement to a known executor ABI. Its full body reports the four contracts passing after repair and withdraws the earlier claim that 1,082 of 1,116 portals were refused at dispatch. It records no named raw run or new KVM workload execution.

The inspected [historical executor source](https://github.com/eunomia-bpf/ebpfos/blob/32b99aa169b9733f24c55873a3ea88f0ccd477ba/tools/component-gen/target_successor_executor.py) routes non-DIRECT operations to `invoke_portal_slow()` and calls DIRECT operations on its fast path after descriptor/resource checks. DIRECT's rejection inside the slow function therefore did not mean rejection at the public dispatch entry. The correction says a proposed atomic-exchange ABI addition was reverted; the landed patch changes no executor behavior. This private executor is historical evidence and is prohibited by today's architecture.

The [whole retained host test](https://github.com/eunomia-bpf/ebpfos/blob/32b99aa169b9733f24c55873a3ea88f0ccd477ba/tests/target-source-closure/test_target_successor_donor_contract.py) checks known-ABI membership, unknown values, correspondence with executor constants and the surviving state-load clause by source text. Those controls protect the inspected expectation; they do not execute a portal or prove every known ABI is compatible with every operation prototype. The four actual contract outcomes are attributed to the commit body, not a newly recovered complete input replay.

## Root cause

Inference from the [contract change](https://github.com/eunomia-bpf/ebpfos/commit/32b99aa169b9733f24c55873a3ea88f0ccd477ba): a probe role was treated as an instruction/calling-convention fact. Separately, reading a defensive check without its callers led to the wrong runtime diagnosis. The common failure across transformed and control inputs contradicted attributing it to one compiler transformation.

## Options and trade-offs

Requiring the actual state operation's ABI preserves its real semantics; demanding that same ABI of an unrelated idle operation overconstrains valid code. Recognizing supported ABIs is a small historical contract repair, while compatibility with the actual operation still needs its signature, arguments and semantics. Adding an executor ABI before tracing the existing fast path costs effort and risks changing working behavior without addressing the failed clause. Today's C++ instruction lifting and typed KOperation contract must derive those facts from the actual source/assembly; they do not reuse the private interpreter or its metadata gates. No stock verifier relaxation, Linux execution gain or performance measurement follows from this host repair. [Actual correction and withdrawn diagnosis](https://github.com/eunomia-bpf/ebpfos/commit/32b99aa169b9733f24c55873a3ea88f0ccd477ba), [Design Compilation, KOperations and P4](../design.md).

## Decision and rule location

The historical idle clause accepts known conventions while the state clause retains its specific load requirement; the mistaken dispatch claim was withdrawn. The executor was unchanged. Current [Design Compilation/Verification](../design.md) owns faithful typed instruction lowering, and [AGENTS.md Safety invariant](../../AGENTS.md#safety-invariant) excludes the private executor route. Complete stock-admitted boot remains **open** in [implementation.md](../implementation.md). [Repair](https://github.com/eunomia-bpf/ebpfos/commit/32b99aa169b9733f24c55873a3ea88f0ccd477ba).

## Notice it early

Compare each failed clause with the actual operation and inspect both the dispatcher and its slow-path callers before adding a new ABI. Run the same contract check on a control input; a common failure may precede the compiler change under study. Known-value tests diagnose recognition only and should not be described as machine execution. [Actual host controls and correction](https://github.com/eunomia-bpf/ebpfos/commit/32b99aa169b9733f24c55873a3ea88f0ccd477ba).
