# VMA iterator loop cuts, 2026-10-12

The final completed native and eBPF KVM runs are under
`results/proto-vma-interval-next-verified-steps-20261012-02/`. The expected
unsplit refusal is `The sequence of 8193 jumps is too complex.`, at 98,310
processed instructions and 1,040 states. The same existing compiler cut
admits the primitive at 362 instructions/27 states and the sixteen-call group
at 419/34. Both primitive and group retain named independent global successes.
The limit is still 1,000,000. There are three cut backedges, 29 conservative
spill cells and a 280-byte record. No live-value encoding, verifier rule or
budget changes for this experiment.

The iterator's outer loop tests the right subtree, then either searches it
or climbs parent links until the current node was a left child. A parent
whose start is beyond the query end terminates the walk. An ancestor whose
end precedes the query start triggers the outer retry. The inlined subtree
search has its own left/right descent loop. LLVM's existing loop analysis
finds all three headers; the reused cut creates a distinct pending control
position at each backedge and retains source PHI values before returning.

The parent and color share an unsigned 64-bit field. The source masks it by
`& -4`, checks for zero, then converts to a pointer; that code stays unchanged.
Observation adapters identify an integer load used by that AND/inttoptr
pattern and log it as a tagged address. Only the logged address portion is
normalized against the private allocation's base; both low tag bits are
retained, including a NULL parent with the black bit set. The adapter returns
the original loaded word. Ordinary pointer and scalar reads keep separate
log kinds. This is comparison transport, not a new source pointer rule.

Private objects follow the configured 192-byte VMA layout and have a sorted
in-order page-offset key, valid parent/child links and accurately recomputed
subtree maxima. Perfect trees are either all black or have red leaves with
a black root; both have equal black height. Physical node placement is
permuted. Every current VMA overlaps its query, matching the iterator's source
precondition. Some fixtures have long intervals mixed with short intervals,
so augmented maxima cannot be inferred from the rightmost interval alone.
The separate linear model scans after the current node and returns the first
later overlap. Duplicate keys retain distinct object identities.

All 8,040 original-native and observation-clone outputs match that independent
model. Both admitted forms complete all requests: 16,080 matches and 156,624
ordered reads, zero errors. Every pending prefix is compared against the
native trace, and the result cell must retain its sentinel. The single-call
form records 384 outer retries, 8,184 parent climbs and 10,920 subtree descents:
19,488 pending returns in total, with at most nine per request. The group has
no pending return on these finite fixtures. Complete re-entry is idempotent;
invalid control positions refuse without modifying the record or inputs.
Call totals also include these two post-completion controls per request.

The first run, `-01/`, matches 12,480 native/BPF comparisons on uniform interval
lengths, with identical admission counts and record shape. However, sorted
starts and uniform lengths make ends monotonic, leaving the outer ancestor
skip/retry path untested. The second run keeps the transformation and source
leaf unchanged, expands only the private fixture and observation coverage,
and explicitly counts all three pending positions. Both completed runs and
all their sources remain compressed. This is a coverage correction, not a
new carried-state representation or a replacement for the first result.

The actual guest is the existing dirty Linux #63 test image named in the
README. Native and BPF run in separate four-vCPU/1-GiB KVM guests. LLVM 18.1.3
compiles the selected actual Linux leaf; the transformation is C++, and the
controller uses libbpf's C API. Kernel banners, image SHA256 and QEMU commands
are retained; no clean-verifier identity is inferred from the banner. Source
reads use a diagnostic nofault adapter, so admission of live typed mmap walks,
locking, object lifetime and compiled re-entry remain open. Query ranges and
constructed interval ends do not overflow.

The [core failure inventory](../../../../../../experiments/proto/archive/loops/core-verifier-loop-cuts/wk-core-failures.csv)
records this source function's loop rejection; the previous
[first-search prototype](../vma-interval-search-verified-steps/README.md) lists
this parent climb as its next distinct question. The maintainer's current
[native-set decision](../../../../../docs/native-set.md) is accepted, with one WK
headline counting its checked calls as satisfied dependencies. No completed
post-set failure ranking was available at selection time. This prototype
runs no whole-image batch, adds no native registration and claims no isolated
WK gain. It answers the selected control-flow question under unchanged limits.
