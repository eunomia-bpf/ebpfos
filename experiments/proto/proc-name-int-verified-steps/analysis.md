# Name lengths, strict prefix limits and unsigned results, 2026-10-12

Raw: `results/proto-proc-name-int-20261012-01/` and `-02/`. The first executes
original Linux and eBPF in separate KVM guests. The second reloads the exact
two accepted objects on the same image for complete named checks, without
executing a source entry. Both runs pass without a failed compiler/guest attempt.

This is the next question listed by the mount-count prototype. WK `163930Z`
records `name_to_int` rejected at the jump limit on 846 unique BusyBox paths.
That overlapping reach count predicts no isolated admission gain. Existing
parser READMEs measure other interfaces; this one uses the supplied `qstr`
length, rejects leading zeros and conservatively rejects a large decimal
prefix before multiplying. The newer native-set-aware ranking remains pending.

One recursive extraction reads canonical IR in place. The selected body is
already complete, with one loop, no external helper and no assembly to lower.
Native code retains the original body. A clone records its two header loads
and byte reads; original and clone agree on the result and untouched source
image. The independent model compares the significant decimal prefix as text
against `429496728` and models count decrements as the actual wrapping i32 IR.
Checked private BPF adapters expose the same ordered accesses. No native
function handles a compiled call.

For `4294967280`, the prefix before the last digit is already at the cutoff,
so the original returns invalid despite the complete value fitting uint32.
For `123x` with length three, the suffix is never read. Leading-zero checking
reads byte zero before the loop when signed length exceeds one; a continuing
loop reads that same byte again. The ordered traces preserve this repeated
read rather than silently reusing it. The length/hash storage and pointer
remain unchanged; no hash field is read.

The declared length is unsigned storage loaded into signed 32-bit control.
The canonical decrement is an i32 add without `nsw`; it wraps. Zero length
still executes the do-while body once. At raw `0x80000000`, the leading-zero
test is skipped, and decrementing the first zero produces `0x7fffffff`.
The provided 4,095 zeros plus `x` then take 4,096 loop reads and 4,095 backedges
before returning invalid. These are private metadata boundary diagnostics,
not valid BusyBox name lengths. They nevertheless distinguish the emitted
function from an unconditional eleven-byte bound. No capped variant is emitted
or claimed tested; real caller range recovery is separate work.

The reused cut redirects the taken edge to a pending return after predecessor
values are stored. Its 19 full-width cells/152 bytes include 13 spills. Resumption
at phase one reloads the pointer, remaining count, accumulator and other
cross-block values, then executes the original header. The source entry and
leading-zero test are not replayed. Source 32-bit cells narrow back to their
original width before their signed/unsigned predicates. The wrapper zero-extends
the unsigned return before the common result store; invalid is 4,294,967,295,
distinct from both the pending sentinel and a 64-bit all-ones value.
No carry encoding, source cap or verifier budget changes.

Unsplit returns E2BIG at 8,193 jumps, 69,716 processed instructions and 828
states; it never executes. Step/group admit independently at 230/293 processed
instructions and 16/24 states under the unchanged million-instruction budget.
Loaded sizes are 161/224 BPF slots and 844/1,129 JIT bytes. These are complete
load statistics, including adapters, not runtime timings.

All 3,026 native original/clone/model checks pass. All 6,052 compiled comparisons
preserve 63,112 ordered reads, complete source bytes and full result values,
zero errors. Native outcomes are 19 leading-zero, 2,746 non-digit and 164
prefix-limit rejections, with 97 accepted conversions. Accepted values reach
4,294,967,279. Normal positive-length cases make at most eleven loop reads;
the high-bit metadata diagnostic makes 4,096. All byte values are tested at
eleven positions; suffixes beyond a source exit remain unread.

Every single-step phase count matches the original/model backedge count:
19,537 edges in 2,689 requests. Grouping leaves 255 pending entries, all in
the long wrapped-count case; all other tested requests complete in one group.
That observation is not a universal group completion bound. All 19,792 pending
prefixes match, with the answer sentinel untouched. Completed and invalid-phase
entries return their status without any read or whole-record mutation.

Complete named logs in run two are 45,107/55,987 bytes. They independently name
the step, group and readers and reproduce code sizes, work and states from
execution. The existing four-vCPU/1-GiB dirty #63 image and LLVM 18.1.3 are
identified in the README/raw; this image is distinct from pristine upstream
and WK's current L1 image. Private mapped input does not establish typed live
names, fault equivalence, lifetime, all-caller range facts or compiled re-entry.
No product change, native registration, new KOperation, whole-image result or
performance improvement is claimed. The README supplies this cut, state,
signed-width and result conversion detail for U's compiler work.
