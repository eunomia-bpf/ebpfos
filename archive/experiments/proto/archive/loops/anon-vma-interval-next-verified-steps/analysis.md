# Anonymous-memory interval iteration, 2026-10-12

The completed separate native/eBPF KVM runs are retained under
`results/proto-anon-vma-interval-next-verified-steps-20261012-01/`. The actual
unsplit control rejects with `infinite loop detected at insn 43`, at 619
processed instructions and 25 states. The existing generic cut admits the
primitive at 341 instructions/29 states and the sixteen-call group at
415/33. Both retain named independent global successes; the limit stays
1,000,000. Three source backedges become pending returns, with 28 conservative
spill cells and a 272-byte record. No record encoding or verifier changes.

The iterator first inspects the current chain's right subtree. A qualifying
subtree enters the inlined left/right search; otherwise source code climbs
masked parent links until the current RB node was a left child. The resulting
ancestor chain points to a separate VMA, whose page offset and virtual extent
supply the interval predicates. An ended ancestor causes the outer retry;
an ancestor beginning after the query end terminates the walk. The result
is the enclosing chain, not the VMA supplying these fields. The source's
`& -4` parent/color mask and zero-parent test remain exactly in that control
flow. The compiler cut does not invent a bound for any of the loops.

Private chains have the configured 64-byte layout, with VMA pointer at 0,
RB node at 32 and subtree maximum at 56. Their VMAs have the configured
192-byte layout, with virtual start/end at 0/8 and page offset at 80. Chains
and VMAs use independent placement permutations. Perfect trees are all black
or have red leaves and a black root, both with equal black height. Their
keys are sorted page starts; duplicate keys retain separate chain identities.
Every current chain overlaps its query, satisfying the iterator's input
condition. Mixed lengths give long intervals separated by shorter ended
ones, and subtree maxima are recomputed over both children and the current
interval rather than inferred from a rightmost node.

The 8,040 original-native and observation-clone results all match an
independent linear in-order search after the current node. Both compiled
forms complete all requests: 16,080 matching results, including NULL, and
169,728 identical ordered address/value/width reads. Chains and VMAs retain
all input bytes. Every pending trace prefix is compared with native, and
the result sentinel must remain untouched. Single-step execution observes
384 outer retries, 8,184 parent climbs and 10,920 subtree descents, totaling
19,488 pending returns; at most nine occur per request. The group has no
pending return on these finite fixtures. Complete re-entry is idempotent,
and invalid control positions refuse without state changes. Call totals
include these two post-completion controls per request.

Tagged parent words are classified for observation by their source
AND/inttoptr use. Only the logged address portion is normalized against
the private allocation base; both low tag bits, including a black NULL
parent, remain. The adapter returns the original loaded value to the source
mask. Ordinary pointer and scalar reads have separate log kinds. This is
comparison transport, not a new source pointer model. All source reads use
a diagnostic nofault helper, leaving live typed chain/VMA pointers, locking,
lifetime and compiled re-entry open. Query ranges and constructed interval
ends do not overflow; arithmetic boundary fields do not establish real mmap
producer validity or general equivalence.

The actual guest is the existing dirty Linux #63 image identified in the
README, with four vCPUs and 1 GiB RAM for each separate run. LLVM 18.1.3/BPF
v3 compiles the selected real Linux leaf. The C++ transformation and libbpf
controller are retained with source snapshots, objects, kernel banners,
image SHA256 and QEMU commands, all compressed. The canonical inputs and
image are read in place. This run passes all host builds and both guests on
its first attempt; the unsplit refusal is the expected negative control.
No clean verifier identity or current WK image result is inferred.

The [core failure inventory](../../../../../../experiments/proto/archive/loops/core-verifier-loop-cuts/wk-core-failures.csv)
records this function's loop rejection, and the
[anon-VMA first-search prototype](../anon-vma-interval-search-verified-steps/README.md)
listed this parent-climb composition as its next question. The current
[native-set decision](../../../../../docs/native-set.md) declares 50 functions and
supplies assembly through checked native kfuncs. Its matching-image admission
effect is pending at selection. This leaf is compiled system logic and needs
no assembly work: no KOperation, native registration, product change or full
batch is built. These finite results supply no isolated WK gain.
