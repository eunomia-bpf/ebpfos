# Parameter names: length first, then dash/underscore comparison

**Question.** Can the unchanged loop split admit canonical `parameq`, keeping
its complete left-string length scan before name comparison, including the
terminating byte? Completed WK `084455Z` records a processing-limit failure
on **838 overlapping BusyBox paths**; no earlier prototype measures this root.

**Setup.** Extract one recursive closure from canonical LLVM 18.1.3 IR in
place. C++ inlines the actual Linux `strlen`; `parameqn` is already inlined
in the canonical root. Apply the existing
[generic split](../integer-parser-verified-steps/shape.cpp) unchanged.
Separate four-vCPU, 1-GiB KVM guests test 90 requests with left lengths
0–4,095, dash/underscore aliases, first/middle/last mismatches, shorter/longer
right names, embedded left NUL, high bytes and bytes after termination.
The original and an observation clone match an independent normalization
and read-order model. Each compiled read prefix matches separate native output.

**Result.** Uncut rejects at **1,000,001 processed instructions**, returning
`-E2BIG` (-7). Both primitives and the sixteen-call group verify independently
with the 1,000,000-instruction limit unchanged:

| Calls per entry | Processed instructions | Record bytes | Comparisons | Pending returns |
|---:|---:|---:|---:|---:|
| 1 | 237 | 152 | 90 | 90,354 |
| 16 | 300 | 152 | 90 | 5,606 |

All **180 separate-native/JIT comparisons** preserve **258,014 ordered reads**,
all input bytes and the exact Boolean result, zero errors. All 90 original
native calls match the model. Independent native traces recover 52,057 length
and 38,297 comparison backedges, matching every single-step phase. Complete
and invalid re-entry preserve the full record; all pending results retain
the sentinel. The first report assumed `-EINVAL` (-22); its failed assertion
and correction remain in raw. No source/object change or guest rerun follows.

## Exact compiler shape for U

Cut `strlen.bb.1.i → strlen.bb.1.i` after a nonzero-byte read and pointer
advance (phase 1). Resume with that already-advanced pointer. The NUL edge
still exits into the original pointer subtraction and `length + 1` arithmetic;
no comparison reads occur while the length scan is pending.

Cut `parameq.bb.3 → parameq.bb.2` after an equal normalized pair at the
advanced comparison index (phase 2). Resume at the original index/length
header test. The initial pair at index zero remains a forward entry, not a
cut. A mismatch still reaches the original false result; the final equal
NUL pair remains part of comparison and reaches the source completion test.
Resumption retains the already computed length and both original string bases;
it neither rescans the length nor replays a previous byte pair.

The unchanged representation has nineteen full-width cells: 0 unused,
1 left pointer, 2 right pointer, 3 unused, 4 phase, 5 result, then thirteen
cross-block SSA spills. Those spills retain argument bases, the advanced
length cursor, captured length/count, comparison index and merged exit values.
PHI predecessor stores execute before each pending return. Completion writes
cell 5, sets phase 3 and returns 1; pending returns 0; complete returns 1
unchanged; invalid/NULL record returns 2. Sixteen finite ordinary calls share
an entry. No state encoding, input clamp or source completion bound is added.
[Exact edges and measured counts](boundaries.csv).

**What it teaches.** Parameter equality has two sequential loops rather than
one short-circuit string comparison. Even an immediate mismatch must preserve
the earlier full length scan. Dash/underscore equivalence applies independently
to each byte; case and other unsigned-byte differences still fail. The source
compares its terminating byte, so a longer right name is unequal.

[Analysis](analysis.md), [measurements](measurements.csv), [cases](cases.csv),
[native controls](native.csv), [native edges](native-edges.csv),
[selection](priority.csv), [attempts](attempts.csv).
Compressed raw: `results/proto-parameq-20261013-preflight/` and
`results/proto-parameq-20261013-01/`. First builds and both KVM guests pass;
the later errno-report correction is separate.

Actual image: Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63, GCC 13.3.0/binutils
2.42, SHA256 `af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
This differs from WK's current L1 image. Stock verifier/JIT semantics and
limits are unchanged. Private checked byte readers leave live memory authority,
lifetime and compiled re-entry open. No new KOperation, native registration,
product rule, whole-image batch or WK admission gain.

```sh
python3 experiments/proto/archive/loops/parameter-name-verified-steps/run.py --out results/<fresh-run>
python3 experiments/proto/archive/loops/parameter-name-verified-steps/extract.py --raw results/<fresh-run>
```

Use `--source <retained-source.bc.gz>` after preflight retirement. Python
orchestrates/reports; LLVM transforms and libbpf control are C++.
