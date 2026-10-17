# Paired bitmap reads across a loop cut

## Question

Can the unchanged generic loop cut admit Linux `_find_first_and_bit`, while
preserving both bitmap reads, aliasing, partial-word results and the source's
unsigned 64-bit extent?

Completed WK `212637Z` records an 8,193-jump failure and **843 overlapping
BusyBox closure paths**. The direct trace records one `kick_pool` event;
the recorded path is `kick_pool → cpumask_any_and_distribute →
_find_first_and_bit`. The callee itself has no direct trace entry.
[priority.csv](priority.csv) retains the selected row, caller and path.
Graph reach is not a predicted admission gain or 843 measured bitmap scans.
Existing single-bitmap prototypes do not measure this paired read question.

## Setup

Extract one canonical LLVM 18.1.3 leaf in place. Reuse the frozen WK
`025513Z` assembly/bit-scan passes for the existing TZCNT lowering and the
[existing C++ backedge cut](../integer-parser-verified-steps/shape.cpp).
Neither source work nor verifier limits receive a new bound. No KOperation,
native registration, product change or carried-state encoding refinement.

The original body and an observation clone run in a separate native KVM
guest. The original retains its TZCNT assembly. An independent bit-by-bit
intersection model checks both native results. The BPF guest executes the
JIT on the same private words and compares every pending read prefix, final
index/value trace, result and unchanged complete input image. The source
reader records both loads in original IR order, first bitmap then second.
Native code supplies no compiled operation.

The 786 inputs cover sizes 0–65,536, empty/all-ones maps, disjoint bits,
complementary words, first/last/middle hits, every bit through position 128
under three extents, large boundary positions and padding beyond the logical
end. Thirty cases alias the two source pointers; the physically separate
second fixture is then deliberately different. Thirteen zero-size cases read
no word. The source size remains 64-bit; the finite allocation is private
fixture storage, not a recovered Linux-wide extent.

## Result

| Calls per entry | Admission / processed instructions | BPF slots / JIT bytes | Comparisons / pending returns |
|---:|---|---|---|
| Uncut | 8,193-jump rejection; 147,711 | unrun | unrun |
| 1 | admitted; 334 | 188 / 905 | 786 / 31,734 |
| 16 | admitted; 313 | 251 / 1,190 | 786 / 1,881 |

Both forms independently verify `bitmap_step`; the sixteen-call group also
has a named independent check. The processed-instruction limit stays at
1,000,000. All **1,572 compiled comparisons and 131,080 ordered word reads**
match the separate native guest, with zero result, read-prefix, input, access,
pending-result, completed-phase, invalid-phase or test-run errors.
Maximum pending returns fall from 1,023 to 63; source work is never truncated.

Per form, 25,891 second-word reads follow a zero first word, and 6,230 reads
come from the aliased-pointer cases. Twenty-one padding-only common bits are
clipped to the original size. The extractor independently reconstructs the
31,734 source backedges from the actual word intersections, rather than
inferring them from a read count alone.

Actual image: Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63,
GCC 13.3.0/binutils 2.42, SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
LLVM 18.1.3/BPF `v3`, four-vCPU/1-GiB KVM. This dirty diagnostic image differs
from pristine upstream and WK's current L1 image; verifier/JIT/limits are
unchanged. No timing or whole-image closure gain is claimed.

## Exact compiler shape for U

Read the initial word pair at index zero before the natural loop. If their
intersection is zero, enter source `.preheader` to advance/check the index;
that initial edge is not a backedge and is not cut.

The sole cut is `_find_first_and_bit.bb.3` (original block `14`) →
`bb.2` (original `.preheader`). Both word loads have completed and their
intersection is known zero. Save the **already tested** word index as the
header's incoming value, select phase 1 and return pending. Resumption at
`bb.2` increments this saved index, checks `index * 64 < size`, and only then
reads the next pair. It does not reread the pair just tested or restart index
zero. Exhaustion remains a normal return of the original size.

The nonzero-intersection path retains the source bit scan and final minimum
with size. The source does not mask the final word before testing it: a
padding-only intersection can leave the loop and then return size through
that minimum. In contrast, a zero final intersection takes a backedge, so
resumption may complete at the extent check without another read.

The unchanged full-width record uses **18 cells/144 bytes**:

| Cells | Saved value |
|---|---|
| 0–2 | First bitmap address, second bitmap address, original 64-bit size |
| 3 / 4 / 5 | Unused wrapper cell / phase / completed result |
| 6–8 | Captured first/second addresses and size |
| 9–13 | Initial intersection, incremented index, word-base bit position, later intersection, source final minimum |
| 14–17 | Incoming loop index, selected word-base position, selected intersection, return-join value |

These twelve spill cells come from the existing two-pass cross-block SSA/PHI
demotion. Incoming stores precede the cut; the representation is not packed
or otherwise refined. Phase 0 captures and enters; 1 resumes the index
header; 2 is complete. Pending returns 0 with the result sentinel unchanged.
Completion writes the source result/phase 2 and returns 1. NULL/invalid phase
returns 2. Sixteen finite ordinary calls group steps without imposing a
bitmap scan cap. Completed and invalid re-entry preserve the whole record,
input and observation trace.

## What it teaches

The cut retains both source reads and both pointer identities. Neither
resumption nor the private adapter skips a recorded event because the other
word is zero or the pointers alias. It works after the pair's intersection
is tested, with no new state encoding or two-bitmap-specific compiler rule.
The source's initial pair and final extent check remain on their own paths.

The tests use private checked word readers and userspace re-entry. Live
bitmap type/lifetime, updates by other CPUs and compiled runtime re-entry
remain open. These finite inputs do not prove every 64-bit extent or pointer
contract.

[Analysis](analysis.md), [measurements](measurements.csv), [comparisons](cases.csv),
[native observations and derived counts](native.csv), [boundaries](boundaries.csv),
[coverage](coverage.csv), [attempt](attempts.csv).
Compressed raw: `results/proto-bitmap-and-20261013-01/`. Both guests and all
report checks pass on the first attempt. WK metadata is read directly from
the nested `212637Z` member of `results/wk-history.tar.gz`, without unpacking
or copying canonical IR/BTF/images.

```sh
python3 experiments/proto/archive/loops/bitmap-and-verified-steps/run.py --out results/<fresh-run>
python3 experiments/proto/archive/loops/bitmap-and-verified-steps/extract.py --raw results/<fresh-run>
```

C++ transforms LLVM and controls libbpf; Python orchestrates and reports.
