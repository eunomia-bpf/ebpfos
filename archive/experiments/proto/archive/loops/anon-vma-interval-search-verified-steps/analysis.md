# Anonymous-memory interval search, 2026-10-12

The completed native and eBPF KVM runs are retained under
`results/proto-anon-vma-interval-search-verified-steps-20261012-01/`. The
unsplit control rejects for `The sequence of 8193 jumps is too complex.`
after 114,689 processed instructions and 1,251 states. The reused loop cut
admits the primitive at 228 instructions/19 states and the sixteen-call group
at 334/26. Both receive named independent global successes. The processed
limit stays 1,000,000. One source backedge is cut; thirteen conservative spill
cells give a 152-byte record. No record encoding or verifier behavior changes.

The selected source leaf includes its subtree search. It checks the root's
augmented maximum, then loads the cached-leftmost chain's VMA pointer and
that VMA's page offset. Inside the loop, subtree maxima select left descent;
otherwise the current chain's VMA supplies page start, page end and page
offset. The computed interval end is `vm_pgoff + ((vm_end-vm_start)>>12) - 1`.
If that interval has already ended, source code descends right. A match
returns the chain enclosing the RB node, not the VMA used to read its interval.
The existing generic compiler cut preserves these original branches and loads.

The source debug metadata identifies a 64-byte `anon_vma_chain`: VMA pointer
at offset 0, embedded RB node at 32 and subtree maximum at 56. VMAs retain
the configured 192-byte layout, with start/end at 0/8 and page offset at 80.
The fixture gives each chain its own VMA, and independently permutes the two
arrays' placements. Tree ordering follows interval starts, not memory address.
Perfect trees have equal black height and valid child/parent links. The
cached-leftmost pointer and each augmented maximum match the actual intervals;
for mixed lengths the rightmost interval alone does not determine the maximum.
Unused fields do not establish a live anon-VMA attachment or mmap lifecycle.

All 4,896 original-native results and observation-clone results match the
independent in-order overlap model. Both compiled forms complete every query:
9,792 matching chain identities or NULL, 118,704 ordered address/value/width
reads and unchanged chain/VMA bytes, zero errors. Duplicate page starts keep
distinct chain identities. The one-call form returns pending 11,736 times,
at most nine per request; each pending read prefix is compared with native,
and its result sentinel remains untouched. The grouped form has no pending
returns on these fixtures. Already-complete re-entry is idempotent, and an
invalid control position refuses without modifying objects or record.
The reported call counts include both post-completion controls per request.

The source adapter reads through the standard diagnostic nofault helper.
That allows comparison of control flow and source observation order on mapped
private objects, while leaving typed live pointers, source locking and lifetime
unmeasured. The test objects include arithmetic boundary values beyond a claim
about ordinary mmap producers. Query ranges and constructed interval ends do
not overflow. The result is finite differential evidence, not general semantic
or lifetime proof, and not admission of the original WK body.

Both runs use separate four-vCPU/1-GiB KVM guests with the existing dirty Linux
#63 image named in the README. LLVM 18.1.3/BPF v3 compiles the actual selected
Linux leaf. Compiler output, exact source/controller snapshots, kernel banners,
image SHA256 and QEMU commands are compressed in raw. The canonical IR/BTF
and image are read in place; the retained derived input is one function. All
builds and both guests pass on the first attempt; the unsplit rejection is
an expected control rather than an execution failure.

The prior [core failure inventory](../../../../../../experiments/proto/archive/loops/core-verifier-loop-cuts/wk-core-failures.csv)
records this function's loop failure, and the
[VMA iterator prototype](../vma-interval-next-verified-steps/README.md) lists
its different field layout as the next question. The current
[native-set decision](../../../../../docs/native-set.md) supplies low-level assembly
through checked native kfuncs and freezes new KOperations. This source leaf
needs no assembly lowering, so this prototype introduces neither a KOperation
nor a native registration. WK's completed post-set failure ranking was pending
at selection; no counts for unblocked dependencies or isolated WK admission
gain are inferred. The system-logic transformation remains a focused prototype.
