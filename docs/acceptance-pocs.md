# Paper claims and acceptance

The required properties remain in [design.md](design.md), with current decisions
in [design/README.md](design/README.md) and dated changes in
[design/changes.md](design/changes.md). Current results and claim limits are in
[WK STATUS](../experiments/wk-whole-kernel/STATUS.md); earlier acceptance
records are in [history](../archive/history/2026-10-27-acceptance-before-refresh.md).

| Paper claim | Acceptance test |
|---|---|
| The BusyBox kernel runs entirely as verified eBPF, except single-instruction KOperations (P1, P8). | Boot the configured image in KVM, run BusyBox and compare with separate native Linux; account for every function, native exception and KOperation, including hardware entry, the verifier and JIT. |
| Compilation is automatic and failures are fixed by class (P2, P9). | Rank every whole-image failure by cause; accept each generic compiler/verifier rule by its whole-image gain and representative native differential test. |
| Whole-image admission and complete call closures are measured separately (P3, P9). | Publish original-function counts for independent body admission and complete source call closures, plus checked in-place bindings; report options A–F per function and the fully proven tier separately. |
| The running kernel can be relinked at low-level entries. | Relink and restore syscall entry, page fault, `__switch_to` and virtio-blk under load in KVM, with native versions in the eBPF link form; retain refusals and compare state and outputs with native Linux. |
| Dyn linking uses the eBPF program/link interfaces (P5). | Exercise entry-replacement `bpf_link`, native program type, cgroup selection, generated operations-table objects and bpftool: publish, replace, refuse incompatible links, restore and retire under load. |
| Minimal components are composed through libbpf (P5). | Start each function as its own component, attach inline holders and functions that cannot be replaced alone, emit component versions as BPF objects, and load/link them through one library and command with BTF/type-version compatibility checks. |
| Kernel frames and calls preserve the source ABI (P1, P4). | Compile the whole image with frames over 512 bytes and the x86 calling convention through LLVM BPF, the upstream verifier and JIT; compare arguments, results, stack state and outputs with native Linux. |
| Verifier budgets and inferred field ranges admit kernel code without added runtime work (P3, P9). | Record each stack, instruction/state or call-depth increase and its whole-image gain; infer ranges from every writer, check them at every write and use BTF facts for loop bounds. Compare emitted call paths with source behavior. |
| Each admitted function declares its verifier guarantee scope. | Record A–F for the current image, retain every option-dependent admission/refusal, and keep source-invariant assumptions separate from proved safety and termination. |
| Changed implementations preserve allowed shared-state effects. | Compare original and changed source fields/ranges, callees, locks, RCU and references before publication; retain incompatible and unresolved pairs and unchanged-source controls. |
| Source typing and write authority are checked statically (P3). | Preserve original write permissions, check typed stores and all-writer facts before verification; report authority changes and their whole-image gain, with no added call-path checks. |
| Linux behavior, including retry completion and partial effects, is preserved (P4). | Differential KVM tests against separate native Linux for each generic lowering and full admitted closure; compare ordinary completion, retry behavior, partial writes and ordering without truncating source work. |
| Calls obey their execution context (P7). | Compose real paths across task, interrupt, softirq and NMI entries; verify lock, IRQ, RCU, reference and sleeping obligations, retaining incompatible-context refusals and native comparisons. |
| Shared layouts can migrate and roll back safely (P5). | Discover all live objects and every layout user of an owned type; quiesce, migrate in place, publish users together and undo on failure, checking retained fields and defaults. Complete the migration-generator theorem for supported changes. |
| Replacement preserves in-flight calls, waits and code lifetime (P5). | Switch under concurrent calls and sleeps; ensure whole-call versions, quiescence, effect rebinding/reversal, retirement and rollback; prove the protocol's stated properties. |
| Different processes can use different component versions over shared objects (P10). | Run selected and unchanged groups together; test task entry, inherited/passed objects, callbacks, task-local view changes and rollback; check each of the three view levels' conditions. |
| Steady-state execution stays close to native and updates provide useful benefits (P6). | Compare the same workloads and source against separate native Linux; measure per-call and application cost, switch/retirement cost and memory; evaluate components against livepatch and sched_ext with matched controls. |
