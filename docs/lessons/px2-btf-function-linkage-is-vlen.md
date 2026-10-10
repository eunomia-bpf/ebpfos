# The libbpf BTF reader exposes function linkage through vlen

The kernel's internal helper spelling is not necessarily a libbpf helper.

## What happened

After the [outlining prototype's KVM run](../../experiments/proto/bpf-loop-four-outline-dispatch/README.md),
a host C++ reader tried `btf_func_linkage(fn)` to inspect the fixture BTF.
Clang 18 rejected the expression: in the public headers this name denotes
`enum btf_func_linkage`, so the expression was parsed as an invalid cast from
`const btf_type *`. The initial source and complete diagnostic remain compressed
under `results/proto-bpf-loop-four-outline-dispatch-20261010/` as
`btf-functions-initial.cpp.gz` and `btf-functions-initial-build.gz`.
[Build verdicts](../../experiments/proto/bpf-loop-four-outline-dispatch/toolchain.csv)
retain the failed and corrected return codes beside the analysis.

## Cause and correction

`BTF_KIND_FUNC` stores linkage in its info field's low bits, exposed by libbpf's
`btf_vlen(fn)`. For `BTF_KIND_FUNC_PROTO`, that same accessor instead counts
arguments. The reader first checks each kind, then uses the appropriate meaning.
The corrected host build succeeds and extracts global linkage 1 for the outlined
record function, with one 4-byte integer argument and an 8-byte integer return.
[The extract](../../experiments/proto/bpf-loop-four-outline-dispatch/btf-functions.csv)
covers the fixture's eleven function definitions. This is a host metadata
inspection, not an additional guest execution or verifier result; the earlier
656 BPF and 1,312 native checks are unaffected.

## Decision and notice it early

Use the declared libbpf API after checking BTF kind. Read kernel internal helper
names in their own headers before carrying them into userspace code.
[Design](../design.md) owns the C++/libbpf interface; [AGENTS.md](../../AGENTS.md)
owns retaining real failures and publishing their analysis and extracts.
