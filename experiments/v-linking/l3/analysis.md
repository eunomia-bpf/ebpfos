# L3: historical cgroup component selection

## Question

Can independent cgroup links compose disjoint syscall and operations-table
selections across update, pin, detach, fork, exec and membership changes without
adding checks to ordinary calls?

## Setup

The historical x86-64 KVM runs used `/workspaces/v-inputs/l3/bzImage`, the L1
source plus V's cgroup changes, and the committed integration overlay rooted
at `2dd4ad70a6565483841558485b457c8691b60d96`. The [configuration](config.json)
records that overlay and exclusions, Clang/LLVM/LLD 18.1.3, pahole 1.31 and
`runtime/tests/test_cgroup_composition_kvm.py`. Inputs were retained under
`/workspaces/v-inputs/l3`; raw output was recorded under `results/v-l3`.
Guest RAM and vCPU counts were not recorded and are not inferred here.
The report uses existing [CSV](results.csv) evidence without another run.

**L6 replaced L3's separate cgroup attachment path with a rule.** This report
records the completed historical implementation; current selection is described
in the [L6 report](../l6/analysis.md).

## Results

| Existing CSV case | KVM checks | Concurrent reads | Errors | Result |
|---|---:|---:|---:|---|
| `composition` | 460 | 26,518,306 | 0 | Pass |
| `reserve` | 460 | 22,585,074 | 0 | Pass |
| `make-test` | 1,558 host; 346 compiler | — | — | Pass |

The ordinary and reserved-entry cases cover Native and JIT syscall/table
selection, disjoint and conflicting owners, expected-version update,
pin/reopen, retained old objects, fork/exec, child inheritance, detach in
either order, last close, cgroup removal and concurrent reads during updates.
Modules unload after retirement. One owner's removal preserves other owners;
competing owners of a syscall slot or original table refuse before publication.
The nearest child selection supplies a complete view with global fallback.

Composition used the cgroup lock and publication/task queueing used
`css_set_lock`. Explicit detach retained the old selection on allocation
failure; last close retained program/table leases while retrying, and cgroup
removal cleared the selection without allocation. No new ordinary-call check
was introduced.

## Limits

The tests cover same-layout syscall and operations selection with source-built
Native staged exceptions. Reader totals are concurrency observations, not a
performance comparison or a universal race-freedom proof. Allocation failure
was reviewed, not deterministically injected. The first module preparation
started before the final kernel; those binaries were discarded, and all
accepted guest modules were relinked with regenerated BTF against the final
image. The CSV retains that preparation event.

General layout migration, complete Linux owner adoption and whole-image
verification were not established. L3's runtime path is historical and was
removed by L6; this report does not recommend maintaining both paths.

## Conclusion

The recorded KVM tests established L3's same-layout composition and lifetime
operations, and its recorded `make test` passed. L6 now provides rule-based
selection, including the cgroup case.
