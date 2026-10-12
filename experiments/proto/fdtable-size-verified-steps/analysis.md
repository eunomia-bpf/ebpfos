# Two searches, two resumption points, 2026-10-12

Raw: `results/proto-fdtable-size-20261012-01/` through `-03/`.
`-01` retains a native fixture abort and incomplete output, with no compiled
guest. `-02` executes the original source and both cut forms in separate KVM
guests. `-03` loads the exact accepted objects on the same image for complete
named global checks; it executes no source entry. [attempts.csv](attempts.csv)
and [measurements.csv](measurements.csv) keep these scopes separate.

The preceding prototype selected `sane_fdtable_size`. WK `163930Z` reports
842 overlapping BusyBox paths blocked by a load exceeding 1,000,000 processed
instructions. It does not report this named body rejected: own-body status is
not checked. This prototype reproduces a budget rejection in a different,
private selected-body fixture and tests one generic cut; it establishes no
WK admission delta. Matching-image native-set-aware ranking remains pending.
The native plan is read; no native import or new KOperation is added.

The canonical source's physical interface passes the maximum descriptor
count separately from the open bitmap pointer and optional range pointer.
The body finds the last open bit. If the closed range covers that bit, it
searches again strictly below `from`, not below `to`. An absent bitmap answer
returns 64; otherwise the selected last bit rounds up to a multiple of 64.
There is no configured sysctl limit test in this body; the preceding list's
“configured limits” description was imprecise. The compiler reads the
original extraction rather than substituting a hand-written search.

The original native body retains `_find_last_bit` and its BSR instruction.
A cloned body inlines both real calls and routes ordinary reads through an
observer. Original and clone results and the complete source image match an
independent bit-by-bit model on 1,442 inputs. The compiled copy reuses WK's
frozen landed assembly plugin: one BSR changes, no unmapped assembly remains.
The saved zero-count pass reports zero intrinsics to lower. No assembly
instruction is newly supported. Both real calls inline at their original
positions; no external helper substitutes a result. All IR, tool binaries,
source snapshots, commands and KVM serial/output are compressed under raw.
Canonical IR and the existing kernel image are read in place.

The two search loops are sequential. An unsuccessful nonfinal word updates
the index and the mask for the next word before taking the backedge. The
shared cut saves predecessor and cross-block values, redirects only that
taken edge to a pending return, and resumes at the corresponding header.
The initial count/mask, optional endpoint checks and second-search setup stay
on their original paths. The same source word may be read in each search;
full ordered observations preserve those repeated reads. The two measured
headers and edge counts are in [boundaries.csv](boundaries.csv), with the
exact record/phase summary in the README for U. The existing 34-cell/272-byte
representation is used unchanged; no carried-state encoding is refined.

The uncut BPF load returns -E2BIG after 1,000,001 processed instructions,
9,886 total states and 9,855 peak states. The one-call and sixteen-call forms
admit at 1,811/1,874 instructions, 176/184 states and 118/126 peak states.
Positive objects remain byte-identical during the separate named load;
translated lengths, JIT lengths and verifier work match compact execution
loads. The logs explicitly check `fdtable_step` for any permitted arguments
and independently check the sixteen-call group. Raising diagnostic log
capacity to 64 MiB retains names without changing a verifier budget.

Both accepted forms complete 1,442 comparisons. In total 150,778 ordered reads
match native; every pending prefix also matches. Source input bytes are
unchanged at every return. Single steps take 62,832 first-search and 8,991
second-search backedges; 157 requests suspend during the second search.
Grouping sixteen calls reduces pending returns from 71,823 to 4,262, with a
maximum 1,023 versus 63 per request. The controller's timeout guard only
flags an incomplete test; it is not compiled into the source. Each complete
and invalid-phase replay checks an unchanged full record and input image.
The uncut form never executes.

Coverage includes 189 initially empty searches, 536 ranges removing all open
descriptors, 27 second searches finding an earlier descriptor, and 690 absent
or ignored ranges. Partial final words and deliberately stored out-of-range
bits distinguish logical bit count from allocation capacity. Seven range
conditions test missing, covering, lower/upper endpoint equality, excluded,
and reversed ranges. Sizes through 65,536 exercise large empty prefixes;
nonmultiples are bitmap diagnostics, not claimed real descriptor-table sizes.
The extract checks each expected word offset, conditional range field read,
source-edge count, complete trace and independent result; tables are at most
1 MB each. No timing or finite-input proof is claimed.

In `-01`, fixture initialization guards writes before original execution.
The 8,320-byte allocation holds an 8,192-byte bitmap at offset 128 but no
additional tail word. The `size=65,535` outside-range-bit input also stores
bit 65,536, reaching byte 8,320; the existing guard calls abort. Buffered
native output is incomplete and returns 134. `-02` enlarges private input to
8,384 bytes, keeps Linux code and source bounds unchanged, and adds phase
checks. Neither a truncated native trace nor that failure is counted among
completed comparisons. This repeats the existing fixture-extent lesson.

The real image is Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63, SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
LLVM 18.1.3 targets BPF v3; KVM has four vCPUs and 1 GiB. The existing dirty
image differs from pristine upstream and WK's current native-aware L1.
Verifier/JIT and limits remain unchanged. Checked private read adapters
establish neither live Linux object authority nor concurrency, ownership,
locking, context or runtime entry integration. This is an accepted compiler
shape with measured stable-input equivalence, not a replaced BusyBox path.
Next distinct candidate is `ktime_expiry_to_cycles`, subject to WK re-ranking
and a check of existing measured questions.
