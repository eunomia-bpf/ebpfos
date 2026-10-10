# An empty void debug alias blocked a real native pointer fact

A void-pointer debug view describes no concrete pointee. Seeding it as type ID zero can block a later native field or return fact for the same SSA value, or falsely make a valid description appear ambiguous.

## What happened

On 2026-10-06, 430623ad excluded zero-pointee debug descriptions from the fact map. pid_delete_dentry's inlined __mptr alias had seeded zero for dentry.d_inode; the repair retained native inode ID 45590. Its minus-72 container access still lacked an enclosing proc_inode view. All 59 target objects stayed byte-identical and unadmitted; paired full stock loads stayed 790/22. Twenty unchanged providers ran cleanly in 1,882 compiled calls, zero gain. Raw: results/v-void-pointer-facts-6531-20261006.tar.gz. [Whole void-pointer fact report](../history/toolchain-before-end-state/v-native-read-trials/BTF-VOID-POINTER-FACTS.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/430623ad).

## Root cause

The whole void-fact report identifies source-debug seeding occurring before native derivation. Inference: absence of a pointee was stored as a conflicting positive fact. [Whole void-pointer fact report](../history/toolchain-before-end-state/v-native-read-trials/BTF-VOID-POINTER-FACTS.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/430623ad).

## Options and trade-offs

Skipping an empty description allows real checked origins to contribute at small analysis cost. Treating void as a trusted record invents source meaning; discarding genuine conflicting concrete facts hides ambiguity. Native field/result checks and raw guards remain necessary, with no inferred enclosing extent, lifetime or writes. This fits today's accurate source descriptions and separate stock capabilities; no admission or performance gain followed. [Whole void-pointer fact report](../history/toolchain-before-end-state/v-native-read-trials/BTF-VOID-POINTER-FACTS.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/430623ad).

## Decision and rule location

Unknown void descriptions no longer occupied the concrete fact map, while actual conflicts remained unresolved. [Design memory and Types and layouts](../design.md), [typed memory model](typed-memory-model.md) and [AGENTS.md](../../AGENTS.md) own honest unknown states. The shadowing bug was fixed; enclosing-allocation proof remains **open**. [Whole void-pointer fact report](../history/toolchain-before-end-state/v-native-read-trials/BTF-VOID-POINTER-FACTS.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/430623ad).

## Notice it early

Give one SSA value both a void debug alias and a real native field/call origin. Pair it with genuinely opaque returns and contradictory concrete records; unknown must neither block known evidence nor become authority. [Whole void-pointer fact report](../history/toolchain-before-end-state/v-native-read-trials/BTF-VOID-POINTER-FACTS.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/430623ad).
