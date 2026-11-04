# An encoded Linux error was classified as an unknown pointer

A Linux pointer return can carry a valid object or an encoded error value. Classifying every integer-to-pointer result as an address loses valid error-return behavior; classifying an error sentinel as a live object grants authority it does not have. The physical return representation must preserve both outcomes and the source checks that distinguish them. [September 21 repair](https://github.com/eunomia-bpf/ebpfos/commit/f51e2c2cac81a44afc512b9e6b63ff2bae7c75c7).

## What happened

On 2026-09-21 [f51e2c2c](https://github.com/eunomia-bpf/ebpfos/commit/f51e2c2cac81a44afc512b9e6b63ff2bae7c75c7) extended the retired C++ pointer-return classifier beyond its zero/small-sentinel case. Negative constants from -4095 through -1 gained the descriptive label `error-pointer-sentinel`; the value -4096 remained an `unowned-computed-address`. Its added IR fixture combined an actual global-object return with `inttoptr i64 -4095`, and a second fixture kept -4096 refused. The classifier's `arena_owned` flag described its old representation analysis; it was not stock-verifier ownership, allocator execution or proof that an error value could be dereferenced. These are committed host-analysis controls, not a new test execution claim.

The earlier [allocation/reference lesson](allocation-reference-protocols.md) records September's distinction between `ZERO_SIZE_PTR` and live objects. The September 21 patch adds a different source value domain: encoded errno must survive returns and comparisons even though it supplies no object extent or lifetime. No raw KVM result is asserted for these two newly recorded fixtures.

## Root cause

The old classifier used address-origin categories for a return value that could instead be a non-dereferenceable source sentinel. Its added constant cases document that distinction, without closing dynamic returns or the producer/consumer/error-checking call graph. [Patch and fixtures](https://github.com/eunomia-bpf/ebpfos/commit/f51e2c2cac81a44afc512b9e6b63ff2bae7c75c7).

## Options and trade-offs

Refusing every numeric pointer return is conservative for dereference authority but leaves legitimate Linux error paths unsupported. Treating every negative number or the whole joined result as a typed live pointer is simpler and unjustified. Preserve the source's exact error values, predicates and error propagation, while proving live-object access separately; generic return-ABI lowering may need distinct scalar and pointer channels. That costs compiler and closure analysis, and any extra transport cost still needs measurement. The September classification alone proves no stock acceptance. [Design P3/P4 and compilation](../../docs/design.md) requires source-faithful C++ lowering rather than restoring the arena-return stub or adding new runtime guards to obtain admission.

## Decision and rule location

The historical classifier recognized the constant sentinel window; the arena route is retired. Current [design verification](../../docs/design.md#verification), [allocation](../history/idioms/allocation.md) and [BPF call ABI lesson](bpf-call-abi.md) own the separate memory and representation obligations. General source-faithful pointer/error returns remain open; the constant fixture is not a delivered general rule.

## Notice it early

Compare ordinary object, NULL, `ZERO_SIZE_PTR`, both error-window boundaries and values just outside it. Follow the source error predicates and errno propagation before any dereference; matching numeric bits alone is not object authority. These boundaries come from the [September fixture](https://github.com/eunomia-bpf/ebpfos/commit/f51e2c2cac81a44afc512b9e6b63ff2bae7c75c7), while additional cases remain available controls rather than claimed executions.
