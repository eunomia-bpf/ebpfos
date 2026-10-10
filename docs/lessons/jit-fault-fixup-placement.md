# Placed JIT instructions also needed matching fault fixups

Machine-code placement is incomplete if the emitted faulting instructions move without their exception-table entries and final-address bindings. A successful normal result does not show that the relocated fault path can recover safely.

## What happened

On 2026-09-19 [a003dab5](https://github.com/eunomia-bpf/ebpfos/commit/a003dab5) withdrew the claim that two relocations were enough for entry. It added exported exception entries, rebinding each fault address while retaining fixup/data encodings, and accounted for arena-base width and per-CPU operands. Raw `results/upstream-jit-faultfixups-kvm-20260919/` recorded two relocations and one exception entry. [b20b7e5b](https://github.com/eunomia-bpf/ebpfos/commit/b20b7e5b) then executed placed code in KVM with four rebound operands/two rebuilt fixups: normal result/effect matched and an unmapped arena read recovered with zero at the moved address.

These used historical modified kernels and retired artifact/placement code. The [phase record](../history/2026-06-to-09-phases.md) gives their bounded scope. This lane did not rerun them, and the arena recovery result is not Linux fault-equivalence evidence.

On September 24 [9dbc73d8](https://github.com/eunomia-bpf/ebpfos/commit/9dbc73d8745fc0c69d884785e0e4355bf339597a) moved both placed fault-region publication and continuation-chain placement before the runtime's page/resource planning. Previously those objects were added afterward. Its host fixture asserted that all three placement operations preceded `primary_resource_count`; the patch records an ordering repair, not a successful new fault or continuation run. Inference from the old and new ordering: an object appended after the mapping inventory is finalized can exist in the image buffer without receiving the planned mapping.

The complete September 23 [3c399abb patch](https://github.com/eunomia-bpf/ebpfos/commit/3c399abb338ff8a1b2482ecea86205d82d248313) removed a command-line flag that asserted a fault sink existed: an export with a fixup stayed non-enterable without a consulted table. [506f45e3](https://github.com/eunomia-bpf/ebpfos/commit/506f45e3c1ba4e7bb474ba55398cd6c2efc69640) then addressed the handoff problem: the donor's registered fault regions did not populate the successor's separate list. It writes sorted exception entries, rebases each instruction displacement, retains EX_TYPE_BPF packed fixup/data words, and links reserved image records. Kernel [9c617c54](https://github.com/eunomia-bpf/ebpfos-linux/commit/9c617c54353cd4c2f2ca5351f18c7e89fc0931fd) exposes the list and eight-record storage; [93103819](https://github.com/eunomia-bpf/ebpfos-linux/commit/9310381947574ff079814773355e77f1e084922c) supplies its lookup from `search_exception_tables()`. These are historical modified-kernel/source changes. The host assertions check ordering, packed words, both list directions, capacity and fault addresses outside their code; they supply no new faulting KVM run.

## Root cause

The placement description tracked visible text operands but omitted exception metadata and other JIT-resolved operands. Fault metadata addresses must correspond to the real final code location.

The immediate [61bf85bb correction](https://github.com/eunomia-bpf/ebpfos/commit/61bf85bbb84969a378309b90c65478c9bf9934b6) also changes the sink scan from x86 byte patterns to aligned BPF pseudo-calls, because those image functions were canonical BPF. Inference from the complete scanner: finding one matching encoded call anywhere in the body still does not establish that an entry-to-fault control-flow path executes it; the fixture varies the target and required symbols, but does not exercise an unreachable matching call. That remaining reachability limit is an inspected-source inference, not an executed false admission. [Instruction-coordinate evidence](instruction-coordinate-domains.md) likewise requires naming the actual representation before decoding it.

## Options and trade-offs

Copying exact bytes is easy but leaves relative targets/fault tables bound to the previous address. Binding complete emitted dependencies and installing correct fault metadata costs loader/toolchain work and must preserve the source Linux recovery semantics. A no-fault test is cheaper but misses the observed defect. This fits P4/P8 obligations without authorizing a private JIT/cache or post-codegen BPF rewriting. Normal and fault paths need independent real execution evidence; no whole-kernel performance result follows.

Completing placement before deriving mappings adds dependency-order effort but includes the actual fault and continuation objects. Mapping only the early text is cheaper and can omit later runtime metadata; reserving an arbitrary excess region conceals rather than establishes each object's required mapping. Today the compiled loader/runtime must account for the complete objects without reviving the private placement/cache path. [September 24 ordering patch](https://github.com/eunomia-bpf/ebpfos/commit/9dbc73d8745fc0c69d884785e0e4355bf339597a).

A donor-side registration is cheap but has the wrong lifetime after handoff. Publishing the successor's actual recovery objects repairs that missing state at metadata and boot-integration cost; carrying symbols or setting an enterable flag cannot replace a real callable recovery path. Sorting and packed-word preservation follow the kernel exception-table contract, while scanning a matching call is only a partial structural check. The [September 23 repairs](https://github.com/eunomia-bpf/ebpfos/commit/506f45e3c1ba4e7bb474ba55398cd6c2efc69640) measure no runtime overhead or complete Linux fault equivalence. Today's [Design Compilation/Bootstrap](../design.md) requires the compiled fault closure and its actual boot state; it does not authorize reviving transplanted JIT artifacts, a private cache or project-specific verifier machinery.

## Decision and rule location

[Design Compilation and Bootstrap](../design.md) own exception conventions and emitted-code availability; [AGENTS.md](../../AGENTS.md) excludes the retired private code/cache route and requires honest raw failures.

## Notice it early

Inspect both emitted operands and exception entries, then fault a moved instruction deliberately and check its actual recovery value and effect.

## Related lessons

[jit return thunk closure](jit-return-thunk-closure.md), [exception table types](exception-table-types.md), [fault semantics](fault-semantics.md), [explicit relocations](explicit-relocations.md).
