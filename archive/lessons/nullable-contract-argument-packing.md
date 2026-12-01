# Packing arguments moved the source NULL permissions

A source pointer parameter's NULL permission cannot be attached by its lowered LLVM argument number. Splitting an aggregate, passing it by address, or adding hidden result storage changes physical arguments without changing the source parameter contract.

## What happened

On 2026-10-06 [7b1b98cc](https://github.com/eunomia-bpf/ebpfos/commit/7b1b98cc) corrected the retired native bridge. Host controls obtained masks 4 instead of 2 after a split aggregate, and 3 instead of 2 for a pointer-containing record. The [complete report](https://github.com/eunomia-bpf/ebpfos/blob/7b1b98cc/experiments/s-composed-perf/README.md#map-null-permissions-through-the-native-aggregate-abi-2026-10-06) records mapping canonical BTF parameter indices through publication's word layout, excluding aggregate pieces, byval storage and hidden sret storage. Twelve host tests passed. Four-vCPU KVM exercised the mixed signature in 4,000 compiled calls, including 2,000 NULL inputs, through drain, rebind and rollback. Diagnostics reported 17,000 ordinary calls; model coverage stayed 985/1,031, with no attributable BusyBox gain. Raw: `results/s-aggregate-null-mask-20261006.tar.gz`.

## Root cause

The producer numbered annotations by LLVM arguments while the consumer numbered source BTF parameters. Aggregate lowering made these different coordinate systems, and a pointer inside a by-value record was incorrectly treated as a pointer parameter.

## Options and trade-offs

Shape-specific exceptions are easy to add but fail on the next aggregate. A common logical-to-physical argument map costs compiler work and preserves source NULL behavior across packing. Refusing an unresolved contract loses coverage safely; granting NULL permission broadly can allow an invalid call, while prohibiting valid NULL inputs changes Linux behavior. The stock verifier must see the actual checked interface. Today's compiled ABI still needs semantic parameter mapping, even though native bridges are removed. The recorded fix established scoped correctness, not a speed improvement.

## Decision and rule location

[Design Compilation and loading/linking](../../docs/design.md) require real typed interfaces, source behavior and matching physical ABIs. [CONTRIBUTING.md](../../CONTRIBUTING.md) forbids relaxing verifier semantics. Preserve parameter identity in compiler lowering; the retired native mask interface is not a current requirement.

## Notice it early

Place a split aggregate before a nullable pointer; include pointer-containing records, byval arguments and hidden results. Check logical parameters against emitted physical arguments and run NULL and non-NULL source-valid cases.
