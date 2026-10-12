# Nested mount counts and delayed namespace writes, 2026-10-12

Raw: `results/proto-mount-count-20261012-01/` and `-02/`. The first run executes
separate native/eBPF guests; the second loads the exact two accepted objects
on the same image for complete named verification and executes no source entry.

The completed WK `163930Z` report records `count_mounts` compiled, rejected
at the jump limit, and blocking 846 unique BusyBox trace functions. This is
an overlapping reach count, not the predicted gain from a compiler rule.
The newer matching-image native-set failure ranking remains pending. The
user's BusyBox priority moves this recorded verifier-limit function ahead of
the allocator write candidate; no existing prototype README measures its
nested count or namespace write.

Canonical source IR is read in place. The selected `count_mounts` body already
contains Linux's inlined `next_mnt`: two loops, no external helper or assembly
operation to replace. The measured source layout is a 312-byte mount and
384-byte namespace. Fixtures reserve 320 bytes per mount; parent, children
and sibling links use the actual 16/96/112 offsets. Namespace count/pending
fields are at 344/348 within its object. The original volatile global is
bound to private input storage; its source load remains unchanged. All source
code, derived IR, objects, commands and guest outputs remain compressed.

The source refuses when existing mounts already reach the maximum or pending
mounts exhaust the remainder. Otherwise it counts the selected subtree in
preorder and only then checks that count against the remaining budget. The
nested helper climbs parents to find the next sibling and stops at the selected
root. A successful exit adds the count to `pending_mounts`; every failed exit
leaves it unchanged. This is a caller-locked namespace operation; the private
fixture establishes no live locking or writer permission.

The unchanged generic cut saves cross-block values and predecessor values
before a taken backedge returns pending. Phase 1 resumes the outer walk with
its next mount/count. Phase 2 resumes the parent climb with its updated parent,
without revisiting the descendant or increasing the outer count. The record
is 26 full-width cells/208 bytes, including 20 spills; no encoding work occurs.
Phase 0 retains the source entry and its one global read. Phase 3 is terminal.
The wrapper sign-extends the source's 32-bit return before the common result
store, preserving `-ENOSPC` as well as zero. The namespace store remains on
the original source exit; no partial count is committed at a suspension.

The unsplit form returns E2BIG at 8,193 jumps, after 95,608 processed
instructions and 981 states. It never executes. Step/group admit at 367/430
processed instructions and 26/34 states under the unchanged million-instruction
budget. Loaded sizes are 248/311 BPF slots and 1,284/1,569 JIT bytes. These
are complete-load work counts, including checked access adapters, not runtime
timings or isolated root-only measurements.

All 280 native original/observation/model requests match the full source image,
return and recursive preorder sequence. All 560 compiled comparisons match
103,510 ordered reads/writes and complete source bytes, zero errors. Every
request reads the volatile maximum exactly once. Source pointer reads stay
within the selected subtree; its outside parent/sibling are never visited.
There are 35 current-count refusals, 85 pending-count refusals, 55 late
refusals and 105 successes. Late refusals still perform all 9,370 subtree
visits and no output write. Successes visit 7,675 mounts and make 105 final
stores, including 15 unchanged-value empty-tree stores. Thirty-five successes
end exactly at the maximum. Near-`UINT_MAX` namespace values exercise the
unsigned budget arithmetic, without claiming walks large enough to overflow
the 32-bit visit counter.

Single-step traces cover 16,900 outer edges and 8,505 parent edges in 125
cases each. Outer edges equal native visits minus one. The extraction counts
parent edges from the actual native sibling-next/parent reads: equality with
the parent's list head triggers the saved parent climb. Each case matches
its corresponding phase count. All 25,405/1,515 step/group pending prefixes
match the native trace and source bytes; maxima are 1,022/63. The result
sentinel remains untouched until completion. Completed re-entry and invalid
phase 99 preserve the complete record and make no additional source access.

The build/execution run and separate named-load run pass without a failed attempt.
Compact execution logs retain the actual unsplit budget rejection. Complete
named-load logs are 66,525/77,459 bytes; they independently admit the step,
group and observers and reproduce work/state/code-size counts. The larger
diagnostic buffer changes no program or verifier budget.

The README identifies LLVM 18.1.3 and the real four-vCPU/1-GiB KVM image,
dirty Linux #63, distinct from pristine upstream and WK's current L1 image.
Private checked reads/writes establish the tested control flow and effects;
typed live objects, lifetime, write authority, locking and compiled re-entry
remain open. No native fallback serves compiled calls. No product change,
new KOperation, native registration, whole-image result or performance
improvement follows. The READMEs now expose the exact shared transformation
and this function's two cut positions for U's compiler work.
