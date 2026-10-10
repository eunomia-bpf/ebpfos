# BTF union members start at zero

A host callback-overlay control attempted to add a union member at bit 64.
libbpf rejected the declaration with `-EINVAL` (`-22`), before the intended
effect check ran. A union alternative starts at zero; a nested struct carries
the callback's nonzero offset. The repaired control preserves that overlay
and refuses to classify the overlapping write as data.

[Analysis and CSV](../../experiments/sc-static-calls/ALLOCATED-TAILS-20261010.md).
Raw: `results/sc-allocated-tails-20261010.tar.gz`
(`btf-union-control.c`, `btf-union-control.log`, `controls-invalid-union.log`,
`controls-final.log`). The minimal libbpf control reproduces the rejected
declaration and the valid nested form. Host diagnostics only; no KVM claim.
The source-span controls live in
[test_object_types.cpp](../../tools/componentizer/static_calls/test_object_types.cpp).
