# Measured XArray conflict iterator

WK's completed `wk-20261013T025513Z` reports an own-body `loop_bound` rejection
for `xas_find_conflict`, behind 843 overlapping BusyBox closure paths. The
recorded caller chain starts at traced `shmem_get_folio_gfp` (29 events).
[priority.csv](priority.csv) preserves the table selection. These counts do
not measure calls to this callee or gains in full-image admission.

All evidence remains compressed in four untracked raw directories, indexed
by [inputs.csv](inputs.csv) and [attempts.csv](attempts.csv):

* `results/proto-xas-conflict-20261013-preflight/`: extraction of the single
  canonical leaf and real helper. Source bitcode, textual IR and extraction
  output are retained; no guest ran.
* `results/proto-xas-conflict-20261013-01/`: source/native/BPF objects were
  built, but the controller failed Clang's array-bounds checks because four
  inherited counter references used cells 12/13 in a two-cell control array.
  The failure and host console remain. No native or BPF entry executed.
* `results/proto-xas-conflict-20261013-02/`: corrected counter references to
  0/1; added source SSA report labels without changing the generic cut.
  Separate native and compiled KVM runs completed 804 native cases and 1,608
  compiled comparisons with zero errors. No phase-3 pending return occurred:
  the later subtree had only one internal node. This pair did not establish
  execution of that returning edge.
* `results/proto-xas-conflict-20261013-03/`: added twelve three-level fixtures
  with a later two-internal-node descent. Fresh separate native and compiled
  KVM runs completed 816 original calls, 816 observed-native calls and 1,632
  compiled comparisons. All three one-step returning edges resumed. No
  source-body or object repair occurred during this final pair.

The counts below use only the final pair; the earlier fixtures overlap.
Native original and observed clone match their results and entire final
images; an independent flattened-range model agrees. The compiled forms
match 143,778 ordered accesses (98,770 reads, 45,008 writes), all results and
final images. Native writes are 21,035 offset stores and 1,469 node stores;
both compiled forms together double those counts. Every returned entry's
entire input image agrees with the native write prefix. Pending result cells,
complete and invalid reentries, test-run status and checked accesses have
zero errors. See [native.csv](native.csv), [cases.csv](cases.csv) and
[writes.csv](writes.csv).

The unchanged three-edge cut carries 58 spills in a 64-cell, 512-byte record.
One-step pending counts are 146 initial descents, 19,579 outer scans/climbs
and 12 later descents. The sixteen-call form has 1,146 external pending
returns, all at the outer loop; other resumptions occur inside its ordinary
calls. Maximum pending counts are 260 and 16. The uncut observed body rejects
at instruction 162 after 219 processed instructions. Accepted forms process
782 and 845 instructions under the same 1,000,000 limit. Global step and
group admission are retained in [measurements.csv](measurements.csv).

The source retains exact iterator writes and cached loads at each cut.
[README.md](README.md) describes all cut positions and resumption behavior;
[boundaries.csv](boundaries.csv), [saved-values.csv](saved-values.csv) and
[source-values.csv](source-values.csv) map the full record for U. Executable
sections and their relocations match across the three object sets; debug
paths may differ ([code-comparison.csv](code-comparison.csv)). Reporting
repairs do not change those executed objects or the generic cut.

Both guests used the same existing dirty Linux diagnostic image, not WK's
current L1 image or pristine upstream. [context.csv](context.csv) retains
the image identity and Clang/LLVM 18.1.3 BPF-v3 identity. Verifier analyses,
JIT and budgets were not changed for this prototype. No KOperation was added.
The canonical IR contains no sibling-skipping branch; current C source's
branch is outside this measurement. Stable private arrays and checked fixture
accesses do not establish live XArray locking, lifetime, source write
authority, runtime reentry or any whole-image admission gain.
