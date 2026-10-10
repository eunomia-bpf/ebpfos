# A void pointer has no concrete BTF pointee to resolve

A host BTF reader must distinguish a pointer to `void` from a pointer to a
concrete record before resolving its pointee type.

## What happened

After the [record-pointer KVM prototype](../../experiments/proto/bpf-loop-record-pointer-argument/README.md),
the initial C++ libbpf reader compiled but returned 6 while processing an entry's
`void *` parameter. The pointer's pointee ID was zero. Calling concrete-type
resolution for it failed the reader's positive-ID expectation. Checking this
sentinel first produced all 12 function rows, including the two 24-byte `Input`
pointer prototypes with retained const/volatile modifiers. [Reader diagnostics](../../experiments/proto/bpf-loop-record-pointer-argument/host-reader.csv)
record return codes 6 and 0; initial/corrected source and output remain in
`results/proto-bpf-loop-record-pointer-argument-20261010/`, compressed.

## Cause and repair

BTF type zero represents void; it is not a missing concrete type requiring
recovery. The reader now labels that pointee void, with kind/size zero, and
resolves only nonzero pointee IDs. Integer arguments have no pointee, a separate
case visible in the argument-kind column. This host extraction repair occurred
after execution and changed no fixture, pointer contract or stock verdict.

## Notice it early and rule location

Handle BTF's void sentinel before using APIs that require a concrete type.
Keep reader failures separate from kernel load failures and retain both outputs.
Evidence rules remain in [AGENTS.md](../../AGENTS.md); related API trap:
[BTF function linkage uses vlen](px2-btf-function-linkage-is-vlen.md).
