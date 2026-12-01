# A string parameter attribute used the enum-only LLVM query

An LLVM parameter marker represented by a string was queried through `Argument::hasAttribute`, which did not accept that argument in the measured compiler. The product pass failed to build before any stock admission could test the proposed lowering. [Trial extract](../../experiments/v-verifier/SCALAR-REGRESSION-20261010.csv).

## What happened

On 2026-10-10 [3aa53b3a](https://github.com/eunomia-bpf/ebpfos/commit/3aa53b3addc46efd804efef3668fc21c1b3279de) retained two failed host builds, `build-tail.log` and `build-units-tail.log`, under `results/v-guard-regression-20261010.tar.gz`. Their errors state that `Argument::hasAttribute` does not accept a string; the correction queries `AttributeList::hasParamAttr`. The same publication records LLVM 18.1.3, actual source/compiler snapshots and separate later stock/KVM outcomes. Neither failed build is a verifier rejection or a guest execution. [Report](../../experiments/v-verifier/SCALAR-REGRESSION-20261010.md), [CSV](../../experiments/v-verifier/SCALAR-REGRESSION-20261010.csv), [actual C++ repair](https://github.com/eunomia-bpf/ebpfos/commit/3aa53b3addc46efd804efef3668fc21c1b3279de).

## Root cause

The query selected the wrong API for the marker's representation. Inference: treating a string parameter marker like an enum attribute hid the distinction until compilation. This is a build-interface failure; it proves no unsafe emitted program. The successful source uses the function's parameter attribute list and index. [Retained error and corrected source](../../experiments/v-verifier/SCALAR-REGRESSION-20261010.csv), [pass](../../tools/componentizer/idioms/scalar_arg_packets.cpp).

## Options and trade-offs

Using the existing string marker with the matching indexed query costs a small C++ repair and keeps declaration/call propagation explicit. Inventing a new enum or replacing the marker with a semantic promise would add toolchain effort without supplying a source bound. Dropping the query would lose the intended ABI choice. A host build catches this concrete error cheaply but cannot establish Linux fidelity, verifier acceptance or runtime performance; those need the separate controls recorded in the [checked-index lesson](truncated-index-check-copy.md). The marker selects storage, not authority, under [the design](../../docs/design.md).

## Decision and rule location

Use the parameter attribute-list query for this string marker, as the committed [scalar packet pass](../../tools/componentizer/idioms/scalar_arg_packets.cpp) does. [The scalar-entry idiom](../history/idioms/scalar-entry-extension.md) owns its ABI meaning; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns truthful host-versus-KVM evidence. No new product check or verifier exception follows.

## Notice it early

Check the actual LLVM API signature against the attribute representation, then compile both consumers that use the shared marker before launching guest controls. Preserve failed build logs separately from the later admitted object, as the [trial extract](../../experiments/v-verifier/SCALAR-REGRESSION-20261010.csv) does.

## Related lessons

[Checked index copies](truncated-index-check-copy.md), [physical argument contracts](bpf-call-abi.md), [compiler fixtures lagging contracts](compiler-fixtures-lagged-call-contract.md), [header layout](../../docs/dev/lessons/frozen-compiler-header-layout.md).

The October18 [P writer-view class/CSVs](../experiments/p-asm-files/entry-writer-20261018/analysis.md) repeats this distinction with Argument::getAttribute(StringRef),which only accepts AttrKind in LLVM18. AttributeList::getParamAttr(index,StringRef) reads the existing generated extent marker. The failed first build remains in results/p-entry-writer-20261018/register-entry-after-build-string-attribute-failed.json.gz;35 corrected host controls pass. The API repair supplies no bound or pointer authority.
