# Mount iteration writes the position after the tree walk

**Question.** Can the unchanged generic loop cut admit Linux `m_next`, keeping
the caller's position unchanged while its tree successor is unfinished, then
writing the exact next mount ID or end position? WK `084455Z` records this
loop-bound failure on **838 overlapping BusyBox paths**. No earlier prototype
measures this iterator. [Selection](priority.csv) gives recorded reach, not an
admission prediction.

**Setup.** Extract one original canonical LLVM 18.1.3 leaf with the real inlined
`rb_next`. Reuse the parser's [C++ cut](../integer-parser-verified-steps/shape.cpp)
unchanged. Separate four-vCPU native/eBPF KVM guests run 3,672 requests over
private original-layout mounts: complete balanced trees, diagnostic chains and
brooms through 65 nodes, every current node, packed parent tags, detached-node
controls and full-width IDs. Original native and observed code match an
independent in-order successor and output-position model.

**Result.** Uncut rejects its loop at instruction 28 after 60 processed
instructions. Both split forms admit independently with the limit unchanged
at 1,000,000. All **7,344 compiled comparisons** preserve the returned mount or
NULL, **41,952 ordered reads**, **7,344 position writes** and complete mount
bytes, zero errors. Every pending prefix matches native while both result and
position remain unpublished.

| Calls per entry | BPF slots / JIT bytes | Processed instructions / states | Pending returns |
|---:|---:|---:|---:|
| 1 | 191 / 1,068 | 230 / 17 | 2,808 |
| 16 | 254 / 1,353 | 293 / 25 | 72 |

Both use fifteen existing full-width spills in a 168-byte record. Its encoding
is unchanged. Done and invalid-phase calls change no state or source output.

**What it teaches.** The source output is part of the function's completion,
not a tree-walk progress counter. A pending return must not advance it. When
no successor exists, the output uses the original current mount's ID plus one,
not the last ancestor visited. Full-width end-position addition also retains
source wrapping; 46 native cases reach a zero end position from UINT64_MAX.

## Exact compiler shape for U

The source already contains both successor loops. The retained `PRE_CUT` listing
names the edges and values below:

| Phase | Taken edge | Saved source state | Resumption |
|---:|---|---|---|
| 1 | `m_next.bb.2` → `m_next.bb.2` | Already-read non-NULL left child (`%21`); original mount (`%3`) and output-position pointer (`%6`); remaining cross-block values | Header PHI `%17` takes that child; read its left link and continue descent. |
| 2 | `m_next.bb.4` → `m_next.bb.3` | Masked parent (`%27`) after comparing its right child with current; original mount and output pointer; remaining cross-block values | Header PHI `%23` makes the parent current; read its packed parent field. Do not repeat the preceding right-child read. |

The shared cut stores predecessor PHI values before each pending return and
spills all cross-block SSA/PHI values conservatively. The initial current mount
and output pointer are captured once. The original `seq_file *` argument is
unused in this leaf; the diagnostic original call supplies NULL for it.
Word 4 selects entry (0), a saved header (1/2), or already complete (3).
Word 5 remains a result sentinel until the original return.

After the walk, **`m_next.bb.5`** reads the successor's ID and computes its mount
address. The no-successor path **`m_next.bb.6`** instead reads the original
mount's ID and adds one with the original 64-bit semantics. **`m_next.bb.7`**
joins both paths, stores the chosen ID through the captured output pointer,
then returns the chosen mount or NULL. Neither the ID read nor the position
write moves before a cut. A sixteen-call wrapper stops on completion and
otherwise returns pending after sixteen finite calls; it imposes no height cap.

The one-call form executes **1,050 left-descents and 1,758 parent-climbs**.
An independent native-history parser checks each phase, the last ID read and
exactly one final position write. [Boundaries](boundaries.csv).

[Analysis](analysis.md), [measurements](measurements.csv), [coverage](coverage.csv),
[comparisons](cases.csv), [attempts](attempts.csv). Compressed successful raw:
`results/proto-mount-seq-next-20261013-02/`; the initial missing-fixture-header
build is retained under `-01/`, with no guest execution.

The test uses the existing #63 dirty image, SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
Its verifier/JIT and limits are unchanged; WK uses a separate L1 context.
Private checked access functions leave live mount lifetime, caller namespace
locking, typed authority and compiled re-entry open. No original admission
gain, product edit, new native-set entry, KOperation or whole-image run.

```sh
python3 experiments/proto/archive/loops/mount-seq-next-verified-steps/run.py --out results/<fresh-run> --linker .build/wk-whole-kernel/20261013T140427Z/linker
python3 experiments/proto/archive/loops/mount-seq-next-verified-steps/extract.py --raw results/<fresh-run>
```

`--source` can consume a retained compressed leaf; `--wk-report` selects the
completed ranking report. Canonical IR, libbpf and image are read in place.
C++ transforms LLVM and controls libbpf; Python orchestrates/reports.
