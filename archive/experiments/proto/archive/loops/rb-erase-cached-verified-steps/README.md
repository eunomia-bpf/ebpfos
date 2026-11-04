# Cached red-black tree removal across returning steps

**Question.** Can the unchanged generic LLVM cut admit `rb_erase_cached`
with its actual `rb_erase` callee while preserving cached-successor selection,
tree splicing, recoloring and writes before pending returns? Completed WK
`184705Z` records a loop rejection behind **841 overlapping BusyBox paths**.
[Selection](priority.csv). Existing READMEs contain no measurement of this
standalone function. The earlier scheduler removal includes augmentation and
weighted sums; it does not answer this plain erasure and cache-field question.

**Setup.** Extract the two actual functions from canonical LLVM 18.1.3 IR in
place. Native retains the original ordinary call. C++ inlines that same body
for observation/BPF and applies the parser's
[unchanged loop cut](../integer-parser-verified-steps/shape.cpp). There is no
assembly, callback to close, private source alloca, new KOperation or product
change. Canonical `rb_erase_cached` physically returns **void**, unlike the
pointer-returning current header. Native uses that actual ABI. Word 5 is only
a diagnostic completion marker; it is not a claimed source result.

Separate four-vCPU native/eBPF KVM guests remove every node from perfect
all-black trees of 1/3/7/31/63/127 nodes and independently inserted red-black
trees of 5/10/31/63 nodes. Insertion orders are ascending, descending,
alternating extremes and balanced. Three cache modes yield **2,004 plans**:
consistent minimum; diagnostic cache set to the victim; diagnostic NULL cache.
All links/colors describe valid trees. The latter two modes deliberately do
not require a correct cached minimum and are not live caller-contract claims.
They exercise successor paths that a consistent cache does not take.

Native runs the original and an observed clone from identical initial bytes.
An independent model checks inorder membership, parent links, colors, black
height, the source's conditional cache update and unchanged padding. Original
and observed final bytes must agree, including erased nodes' stale links.
After every compiled return, the entire input must equal the initial input
plus exactly the native writes seen so far. Intermediate trees need not
satisfy the completed-tree invariants.

**Result.** Unsplit rejects at instruction **34** after **58** processed
instructions. Step/group admit independently at **1,388/1,451**, with the
**1,000,000** limit unchanged. All **4,008 compiled comparisons** match 2,004
separate-native original removals, **173,856 ordered accesses** and **41,994
writes**, zero errors. All pending read/write prefixes preserve the exact
partial mutation and completion sentinel. Maximum pending returns are **14**;
the sixteen-call group completes these tested plans without pending, and sets
no source bound. Original WK admission gain remains **zero**.
[Measurements](measurements.csv), [comparisons](cases.csv), [coverage](coverage.csv).

## Exact compiler shape for U

Cut the taken edges below **after predecessor PHI stores and all source
effects in the iteration**. Labels come from the retained `PRE_CUT` listing;
`.i` identifies blocks from ordinary inlining of the real erasure body.

| Phase | Source latch → header | Saved PHI words | Resumption |
|---:|---|---|---|
| 1 | `rb_erase_cached.bb.3` → same block | 60 | The next left child has been read and found non-NULL. Make it current and read its left field. |
| 2 | `rb_erase_cached.bb.5` → `.bb.4` | 61 | The masked parent is saved after its right child equals current. Make that parent current and read its packed parent/color word; do not repeat the preceding right-child read. |
| 3 | `rb_erase.bb.12.i` → same block | 65/66 | Save the already-read next successor and previous successor as its parent. Continue left descent; do not restart from the victim's right child. |
| 4 | `rb_erase.bb.33.i` → `.bb.21.i` | 75/76 | Save the new parent and previous parent as the deficient child. Continue black-height repair after the completed sibling recoloring/rotation effects. |

Retain original victim/root arguments, the cache-field address and every
cross-block source value. A cached-successor walk finishes at
`rb_erase_cached.bb.6`, which writes the successor into the cached field
**before** entering actual erasure at `.bb.7`. That write can therefore precede
a later pending erasure/repair return. Do not delay it until overall completion,
repeat it during resumption, or roll back earlier tree stores. The erasure
prefix likewise keeps successor splicing, parent/color stores and earlier
rotations in source order.

The unchanged conservative record occupies **99 words/792 bytes**, with 93
saved source cells. Words 0/1 supply victim/cached-root addresses; 2/3 are
unused, 4 is phase, 5 the completion marker. Words 6/7 capture the arguments;
8 retains the cache-field address. The header words above save the corresponding
cursors. [saved-state.csv](saved-state.csv) maps every word to emitted source
stores, including parent/color intermediates and cross-block reloads. No
slot-sharing, pointer encoding refinement or per-loop record is introduced.

Phase 0 starts the original prefix, 1–4 resume their headers, 5 is complete.
Pending returns 0 with word 5 untouched; completion stores marker zero and
returns 1. Already complete returns 1; invalid/NULL record returns 2. Done
and invalid-phase re-entry change no bytes. The sixteen-call wrapper stops
on source completion and otherwise returns pending after sixteen finite calls.
The compiled single-step phase counts are **251 / 324 / 300 / 4,716**; native
edges are not separately instrumented. Ordered accesses and complete write
prefixes are the independent native comparison. [Boundaries](boundaries.csv).

**What it teaches.** Plain cached erasure needs the saved successor/parent
and repair parent/child, while preserving mutations already made. A cache
update may belong to the source prefix rather than function completion. The
same generic cut handles this smaller body without scheduler augmentation.
The enclosing live call would still need its original protection and object
lifetime through re-entry; those obligations are not established here.

[Short analysis](analysis.md), [attempts](attempts.csv), [native results](native.csv).
Compressed raw: `results/proto-rb-erase-cached-20261013-preflight/`, `-01/`,
`-02/`; `-02` completes both guests. The old linker had retired, and the first
signature expectation stopped source preparation; `-01` then found the absent
derived leaf before KVM. Both setup failures remain distinct from verification.

Actual existing image: dirty Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63,
GCC 13.3.0; SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
It differs from WK's L1 image; verifier/JIT and budgets remain unchanged.
LLVM is 18.1.3/BPF v3. Checked private reads/writes leave live pointer typing,
writer authority, locking and compiled runtime re-entry open. No new native
entry, KOperation, whole-image run or live BusyBox execution gain.

```sh
python3 experiments/proto/archive/loops/rb-erase-cached-verified-steps/run.py --out results/<fresh-run> --source results/proto-rb-erase-cached-20261013-preflight/leaf.bc.gz
python3 experiments/proto/archive/loops/rb-erase-cached-verified-steps/extract.py --raw results/<fresh-run>
```

Omit `--source` to extract these actual functions with the available WK linker;
`--linker` selects its path. Canonical IR, BTF and images stay in place.
