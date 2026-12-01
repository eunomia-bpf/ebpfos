# The libbpf BTF reader exposes function linkage through vlen

The kernel's internal helper spelling is not necessarily a libbpf helper.

## What happened

On 2026-10-10,
[commit abe20a99](https://github.com/eunomia-bpf/ebpfos/commit/abe20a990e7f99683548161e9a14c9bccdf6d76f)
retained the failed metadata reader and its correction.

After the [outlining prototype's KVM run](../experiments/proto/archive/loops/bpf-loop-four-outline-dispatch/README.md),
a host C++ reader tried `btf_func_linkage(fn)` to inspect the fixture BTF.
Clang 18 rejected the expression: in the public headers this name denotes
`enum btf_func_linkage`, so the expression was parsed as an invalid cast from
`const btf_type *`. The initial source and complete diagnostic remain compressed
under `results/proto-bpf-loop-four-outline-dispatch-20261010/` as
`btf-functions-initial.cpp.gz` and `btf-functions-initial-build.gz`.
[Build verdicts](../experiments/proto/archive/loops/bpf-loop-four-outline-dispatch/toolchain.csv)
retain the failed and corrected return codes beside the analysis.

## Root cause

`BTF_KIND_FUNC` stores linkage in its info field's low bits, exposed by libbpf's
`btf_vlen(fn)`. For `BTF_KIND_FUNC_PROTO`, that same accessor instead counts
arguments. The reader first checks each kind, then uses the appropriate meaning.
The corrected host build succeeds and extracts global linkage 1 for the outlined
record function, with one 4-byte integer argument and an 8-byte integer return.
[The extract](../experiments/proto/archive/loops/bpf-loop-four-outline-dispatch/btf-functions.csv)
covers the fixture's eleven function definitions. This is a host metadata
inspection, not an additional guest execution or verifier result; the earlier
656 BPF and 1,312 native checks are unaffected.

## Options and trade-offs

Copying the kernel helper name saves lookup effort but assumes a userspace API
that the included public headers do not declare. Calling libbpf's accessor
after checking the BTF kind uses its real C API and preserves the linkage fact
needed to interpret independent global verification. Reading raw info bits
could recover the same format but duplicates format handling without improving
Linux fidelity or stock admission. This host reader has no measured runtime
cost; none of these choices changes emitted program semantics or verifier
budgets. The accessor approach fits [design's C++/libbpf boundary](../../docs/design.md).

## Decision and rule location

Use the declared libbpf API after checking BTF kind. Read kernel internal helper
names in their own headers before carrying them into userspace code.
[Design](../../docs/design.md) owns the C++/libbpf interface; [CONTRIBUTING.md](../../CONTRIBUTING.md)
owns retaining real failures and publishing their analysis and extracts.

## Notice it early

Check the declaration in the actual public headers and the BTF kind before
interpreting `vlen`. Keep the failed host build separate from the already
completed guest load and execution observations, as the linked toolchain CSV
does.

## Related lessons

[Global outlining](px2-global-record-dispatch-admits-with-more-stack.md),
[static linkage](px2-static-record-dispatch-admits-with-more-work.md) and
[public BTF ambiguity](canonical-global-btf-ambiguity.md).
