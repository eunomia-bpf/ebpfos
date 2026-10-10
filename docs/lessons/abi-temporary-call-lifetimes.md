# Sequential ABI temporaries accumulated past the BPF stack limit

Compiler-created argument frames and aggregate-result slots can outlive their actual call when their IR has no lifetime information. Sequential source calls then consume stack as if every temporary were simultaneously live.

## What happened

The [2026-10-06 I record, Step 57](../history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md) documents [0cb77ac0](https://github.com/eunomia-bpf/ebpfos/commit/0cb77ac0): call-local lifetime markers let sequential or mutually exclusive private frames reuse storage. Thirty-two six-argument calls and 64 aggregate-result calls failed baseline BPF emission, then emitted with matching native results on 100,000 inputs each. In the paired 1,020-root recipe, stack first failures fell 29→8; nineteen exposed variadic-call failures, one IRQ assembly, and only `serial8250_tx_chars` newly emitted. Matching KVM loaded 826 objects and still admitted the identical 24; the UART object rejected for too many different kernel calls. No composition was repeated. Raw: `results/i-codegen-lifetimes-20261006.tar.gz` and `results/i-codegen-lifetimes-objects-20261006.tar.gz`.

## Root cause

The record identifies missing compiler-owned temporary lifetimes. Inference: aggregate lowering converted source call-local state into function-wide stack pressure.

## Options and trade-offs

Separate function-wide slots simplify lowering but waste stock stack capacity. Marking exact lifetimes costs compiler analysis and allows backend reuse without copying original Linux data. It is sound here because arguments are decoded into SSA before the source body and the private frame address does not escape; result storage ends only after its SSA load. Aliased or suspended storage needs a longer real lifetime. Blind reuse risks corruption, while per-CPU spilling changes reentrancy and raising budgets is prohibited. This fits today's generic compiled-call ABI; emission improvements alone establish neither admission nor runtime speed.

## Decision and rule location

[Design Compilation and Loading and linking](../design.md) require faithful typed calls. [AGENTS.md](../../AGENTS.md) keeps verifier budgets unchanged and requires honest execution scope. The temporary-lifetime repair belongs to compiler lowering, not a new runtime allocator or permission rule.

## Notice it early

Compile many sequential and branch-exclusive wide calls. Inspect temporary escape, lifetime endpoints and actual frame size; report the next failure after stack repair instead of counting cleared diagnostics as admissions.
