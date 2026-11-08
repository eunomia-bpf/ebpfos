# Registration object pairs do not close the callback set

Reading a destination and callback from the same source descriptor can retain
their pairing, but known initialized descriptors do not enumerate every public
input or later writer. Treating those pairs as a closed runtime binding loses
possible registrations; taking their Cartesian product loses source precision.

## What happened

On 2026-10-10 [34b00807](https://github.com/eunomia-bpf/ebpfos/commit/34b00807de487d19cadf1e92c2e9ab71965c60bf)
published [source registration pairs and CSV](../archive/experiments/sc-static-calls/REGISTRATION-PAIRS-20261010.md).
The C++ LLVM 18.1.3 query materializes `trace_event_reg` and
`tracepoint_add_func` from canonical IR/BTF read in place. Each of four
registration/unregistration sites initially has an unpartitioned 206-function
probe domain. Projection retains 289 initialized descriptor/tracepoint pairs,
each with one probe, and an unresolved residual. Repeated pairs across sites
are not unique components or executed registrations.

Eleven [compiler-control variants](../../tools/componentizer/static_calls/test.py)
pass, including erased slots, immutable objects, destination/class stores,
copies, partial/atomic writes and unknown public stores. Every mutable binding
stays incomplete and a forced selection refuses. Indirect controls pass on
retry; three final-plugin discovery controls remain unchanged. The
[completed archive assessment](../history/data/sc-registration-pairs-20261010.tar.gz.md)
retains malformed-source and header/build failures separately. Raw is
`results/sc-registration-pairs-20261010.tar.gz`; no KVM or new whole-image
discovery round was run, and no admission gain is measured.

## Root cause

Pairing is a fact about source value production, not exhaustive knowledge of
all callers and writes. The [source/control patch](https://github.com/eunomia-bpf/ebpfos/commit/34b00807de487d19cadf1e92c2e9ab71965c60bf)
keeps public-input uncertainty even with immutable known descriptors. Explicit
destination stores can select other objects; unsupported writes prevent
partition refinement. An erased pointer slot supplies stored values without
a callable field prototype or memory authority. These are distinct contracts.

## Options and trade-offs

These alternatives are inferred from the [implemented analysis](../../tools/componentizer/static_calls/README.md).
Keeping the full unpartitioned probe domain is conservative and simpler, but
adds unrelated candidate dependencies. Pairing actual initialized objects and
following explicit writers costs source-flow analysis and preserves precision
without changing instructions. Dropping unknown residuals could make an
incomplete set selectable and violate Linux registration behavior. Expanding
unknown input into every known pair still fails to describe unknown objects.
The chosen positive pairs plus explicit residual preserve the source's loads
and unresolved cases; partial/copy/atomic writes remain conservative. Accurate
BTF/LLVM prototypes and independently verified targets are still required by
[Design P3/P4 and mutable call bindings](../../docs/design.md). Stock limits are
unchanged; runtime performance and whole-image admission effects are unmeasured.

## Decision and rule location

`registrationValues`, `projectRead` and `objectAddresses` in the
[static-call pass](../../tools/componentizer/static_calls/pass.cpp) own paired
source producers and residual uncertainty; [indirect load flow](../../tools/componentizer/static_calls/indirect_calls.h)
retains the same object partitions. The [fixture](../../tools/componentizer/static_calls/paired_field_fixture.c)
and controls own known-pair/refusal checks. [Design call bindings and switching](../../docs/design.md)
still require closed verified targets and recorded registration effects before
publication. This host refinement closes no callback field or effect ledger.

## Notice it early

Give two descriptors different destinations and probes, then mutate only one
field or erase its stored pointer type. Include public callers with immutable
known objects, explicit stores, copies and partial/atomic writes. Check both
positive pairing and residual uncertainty, then try selecting an incomplete
binding: a smaller candidate table must not become a publication permission.

## Related lessons

[Static-call bindings](static-call-bindings.md),
[source inventories and ownership](source-census-authority.md),
[registration markers versus pointer contracts](registration-tags-versus-pointer-contracts.md),
[equal storage versus callback closure](equal-storage-graphs-do-not-close-callback-merge.md).
