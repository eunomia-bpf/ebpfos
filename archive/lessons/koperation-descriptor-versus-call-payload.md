# A descriptor family did not describe each KOperation payload

One registered machine-operation descriptor can cover several payloads with different semantics and authority. Aggregating the descriptor table once does not establish which operation each actual call requests, or retain that information after proof expansion removes the original pairs. [Complete repair](https://github.com/eunomia-bpf/ebpfos-linux/commit/8b1a8775cc39d860ced4ff466ea61471eae6e684).

## What happened

On 2026-08-22 kernel [8b1a8775](https://github.com/eunomia-bpf/ebpfos-linux/commit/8b1a8775cc39d860ced4ff466ea61471eae6e684), pinned by parent [34e310b9](https://github.com/eunomia-bpf/ebpfos/commit/34e310b9280fae2ba3960b364a601f99c910e7c0), added a descriptor `requirements(payload, ...)` function. The program scan now resolves each actual sidecar/call pair, accumulates its capability/effect masks and hashes its semantic record in call order. Fixed-identity descriptors keep their existing fields as the compatibility path. Repeated calls using one descriptor are separate instances, not one table entry.

The complete patch stores those exact requirements before verifier-only proof expansion temporarily removes the pairs, gives that retained result priority even while the descriptor table still exists, and preserves it after JIT table teardown. Its KUnit source tests two payloads through one descriptor, rejection of a third payload, retained requirements while program length is temporarily zero, and table removal. These are inspected assertions, not a recovered guest authority test or equivalence proof. The parent pin commit identifies no raw result; no missing execution is filled in here. [Kernel implementation and fixtures](https://github.com/eunomia-bpf/ebpfos-linux/commit/8b1a8775cc39d860ced4ff466ea61471eae6e684).

## Root cause

Inference from the old/new aggregation: descriptor identity was mistaken for operation-instance identity. The old code visited descriptors rather than source call pairs. Once expansion replaced the pairs, recomputing requirements from the current representation also lost the original payloads. This is the actual call/metadata correspondence problem, not evidence that any malicious payload successfully executed. [Complete patch](https://github.com/eunomia-bpf/ebpfos-linux/commit/8b1a8775cc39d860ced4ff466ea61471eae6e684).

## Options and trade-offs

Giving every payload its own descriptor simplifies lookup but enlarges registration and toolchain maintenance. A pure per-payload requirements function keeps a finite family compact at decoding/aggregation effort; retaining its result before transformation preserves the facts needed afterward. Using one broad family-wide mask may conservatively overstate authority but cannot bind the exact requested semantics. Recomputing from a representation that has lost the pairs cannot recover them. The historical call-ordered hash distinguishes the tested instance sequences; it is not a semantic proof or a new product requirement to hash every execution. No stock budget, Linux behavior or measured runtime speed changes from this bookkeeping repair. [Implementation and KUnit controls](https://github.com/eunomia-bpf/ebpfos-linux/commit/8b1a8775cc39d860ced4ff466ea61471eae6e684).

## Decision and rule location

The old substrate chose exact per-call requirements retained across expansion/JIT phases. Today's [Design P1/P3/P4](../../docs/design.md) requires each single-instruction KOperation's actual operands, effects and proof/emission correspondence. [CONTRIBUTING.md](../../CONTRIBUTING.md) forbids redundant identity gates and private verifier/JIT machinery. The whole August [compiler document](https://github.com/eunomia-bpf/ebpfos/blob/75ca5307a3d8286ff2e2c1c603a55c45dda1b14b/docs/component-compiler.md) describes a restricted-provider signing/admission package, not today's automatic unmodified-Linux compiler; its signed masks and native control plane are retired.

## Notice it early

Exercise two distinct payloads through the same descriptor and inspect the exact requirements before and after representation changes. Include repeated calls and the invalid payload already present in the fixture. Separate these source assertions from actual stock admission and hardware semantics. [KUnit controls](https://github.com/eunomia-bpf/ebpfos-linux/commit/8b1a8775cc39d860ced4ff466ea61471eae6e684).
