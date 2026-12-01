# BTF union members start at zero

An invalid test type can stop a callback-write negative before the compiler
examines the write. BTF union alternatives share offset zero; a nonzero field
offset belongs inside an alternative struct.

## What happened

On 2026-10-10, [5c5360bb](https://github.com/eunomia-bpf/ebpfos/commit/5c5360bb)
retained the original declaration failure and repaired controls.
A host callback-overlay control attempted to add a union member at bit 64.
libbpf rejected the declaration with `-EINVAL` (`-22`), before the intended
effect check ran. A union alternative starts at zero; a nested struct carries
the callback's nonzero offset. The repaired control preserves that overlay
and refuses to classify the overlapping write as data.

[Analysis and CSV](../archive/experiments/sc-static-calls/ALLOCATED-TAILS-20261010.md).
Raw: `results/sc-allocated-tails-20261010.tar.gz`
(`btf-union-control.c`, `btf-union-control.log`, `controls-invalid-union.log`,
`controls-final.log`). The minimal libbpf control reproduces the rejected
declaration and the valid nested form. Host diagnostics only; no KVM claim.

## Root cause

The fixture encoded a struct field offset as a union member offset. libbpf
rejected the metadata construction, so this initial failure did not exercise
callback attribution at all. The valid nested representation still overlaps
the same data bytes with a callback field. [Minimal control and final suite](../archive/experiments/sc-static-calls/ALLOCATED-TAILS-20261010.md).

## Options and trade-offs

Removing the overlay would cheaply make the fixture run, but lose the negative
that protects callback effects. Accepting malformed BTF would require changing
the type API and would misrepresent Linux layout. A nested struct within a
zero-offset union takes a little fixture work and preserves the intended
overlap with the normal libbpf C API. It changes no stock verifier semantics,
product runtime cost or Linux memory operation. This fits the source-derived
type/effect obligations in [design Compilation and Components](../../docs/design.md).

## Decision and rule location

The valid overlap control lives in
[test_object_types.cpp](../../tools/componentizer/static_calls/test_object_types.cpp);
the span analysis remains in
[indirect_calls.h](../../tools/componentizer/static_calls/indirect_calls.h).
Use the type API's actual representation, and keep setup failure separate
from the effect verdict. [Evidence scope](../../CONTRIBUTING.md).

## Notice it early

Check every type-builder return before invoking the pass. Retain a minimal
valid/invalid layout pair so a metadata error cannot be reported as an
observed callback-write result.

## Related lessons

[Union embedding type walk](union-embedding-type-walk.md),
[allocated flexible-tail write spans](allocated-flexible-tail-write-span.md).

The [October 14 same-pointee union check/CSV](../archive/experiments/sc-static-calls/UNIFORM-POINTER-UNIONS-20261014.md)
repeats this setup trap: the first extended control requests a nonzero union
member offset and stops at `control unions`, before testing pointer inference.
The corrected zero-offset alternative contains a struct with its pointer at
bit 64; the partial alternative is a valid integer bitfield. The corrected
baseline reaches and fails `same nominal pointee`; the candidate passes all
14 new checks and the existing suite. Initial failure and paired verdicts are
retained in `results/sc-uniform-pointer-unions-20261014/evidence.tar.gz`.
These are host compiler controls, with no KVM or admission claim.
