# VMA interval search, 2026-10-12

`results/proto-vma-interval-search-verified-steps-20261012-01/` contains the
completed separate native and eBPF KVM runs. The actual unsplit search
rejects for `The sequence of 8193 jumps is too complex.` at 98,307 processed
instructions. The reused C++ loop cut yields one independently verified
primitive at 204 processed instructions and a sixteen-call group at 331,
with 17/26 states and the unchanged 1,000,000-instruction limit. The record
is 144 bytes, with twelve conservative spill cells. No record representation
or verifier analysis is changed for this experiment.

The selected prepared leaf already contains the inlined subtree search. Its
one loop has a merged backedge choosing either a left child with a sufficiently
large subtree maximum, or a right child after the current interval ends
before the query. Initial checks reject an empty tree, a root maximum below
the query start, or a cached-leftmost start beyond the query end. Source
page-end arithmetic uses `vm_pgoff + ((vm_end-vm_start)>>12) - 1`. A return
is the original containing VMA, 136 bytes before its RB node. Returning an
arbitrary overlapping node would be wrong when an earlier node also overlaps.

The fixture uses the source layout retained in the selected debug metadata:
192-byte `vm_area_struct`; `vm_start`/`vm_end` at 0/8, `vm_pgoff` at 80,
`shared.rb` at 136 and its subtree maximum at 160. Perfect trees have equal
black height and sorted in-order page offsets; ties are allowed. The cached
leftmost pointer and every subtree maximum are constructed from those same
intervals. Physical object placement is permuted rather than in tree order.
The full objects remain unchanged through both native runs and compiled
execution. Only these source-read fields are used; this does not construct
live mmap objects or establish locking and publication discipline.

All 4,032 native original/observation-clone results agree with a separate
linear in-order overlap model. Both compiled forms complete the same queries,
producing 8,064 matching object identities and 77,928 matching ordered reads.
Reads retain address, width and pointer/value distinctions, with addresses
normalized within each separate allocation. The one-call form returns pending
7,632 times; the sixteen-call form has no pending returns in these trees.
Completed re-entry is idempotent, and an invalid control position refuses
without further state changes. No source loop cap is added. Query ranges do
not wrap, and constructed source interval ends do not overflow.

Source pointer reads are observation adapters using the standard nofault read
helper. This isolates branching, unsigned arithmetic and source access order;
it does not admit live typed VMA walks or their lifetime. In both guests the
same existing test image boots with four vCPUs and 1 GiB RAM. Its full dirty
Linux #63 banner, image SHA256, LLVM compiler output and QEMU commands remain
in compressed raw. The source extraction uses one real leaf from WK's current
prepared module; the canonical source IR, BTF and images are read in place.
No compiler/verifier identity is inferred from a clean source revision.

The prior [core cut inventory](../../../../../../experiments/proto/archive/loops/core-verifier-loop-cuts/wk-core-failures.csv)
records this function in the jump-complexity class; its
[source-shape table](../../../../../../experiments/proto/archive/loops/core-verifier-loop-cuts/canonical-core-boundaries.csv)
identifies the single unbounded loop. The highest twenty-root returning-step
questions were already measured, so this is the next distinct interval-tree
question from that core inventory. The last completed WK report at selection
still lists 190 loop and 179 branch-complexity failures. The
[maintainer's native-set plan](../../../../../docs/native-set.md) is current, but no
completed post-set ranking exists yet. This result predicts neither which
new first failure those dependencies expose nor an isolated WK gain.

The next unanswered interval-tree question is `vma_interval_tree_iter_next`:
its search includes climbing tagged parent links as well as subtree descent.
It should be re-ranked against WK's native-set results when they become
available; it is not another encoding refinement of this continuation record.
