# Removing a store whose high bits the source never reads

**Question.** Can the compiler remove normalization of a shared byte cell
without assuming its incoming high bits are zero?

**Setup.** A C++ LLVM pass checks all loads from each physical carried cell.
It removes a narrow/widen store back to the same cell only when every read
observes at most the stored low bits and no intervening write changes them.
Rebuild `strpbrk` with/without removal, one/sixteen step calls per entry.
Fresh native and separate BPF KVM guests using the stock JIT compare 1,961 inputs, both
clean and with nonzero high bits inserted before every pending resume.
No whole-image run or product change.

**Result.** One normalization store is removed. The 96-byte record stays
unchanged. IR load/store sites fall 16/16 → 15/15; the BPF step falls
87 → 84 instructions and 14 → 13 record stores, with 12 loads unchanged.

| Store | Calls per entry | BPF slots | JIT bytes | Processed instructions |
|---|---:|---:|---:|---:|
| Retained | 1 | 162 | 838 | 241 |
| Removed | 1 | 159 | 824 | 228 |
| Retained | 16 | 225 | 1,123 | 316 |
| Removed | 16 | 222 | 1,109 | 300 |

All four independently checked forms admit with limits unchanged. All
**15,688 comparisons** preserve native pointer results, both source arrays
and **3,708,560 ordered byte reads**, zero errors. High-bit controls make
**2,920,566 cell writes** across **973,522 resumes**. Pending counts match.
The first controller build failed on missing loop braces; no guest ran.
The corrected snapshot supplies all execution measurements.

**What it teaches.** The source's observed bits can justify removing a
store even when the whole incoming word has no range bound. Physical high
bits differ between forms, but all source reads discard them. This requires
compiler-private cells with no external full-word observer; it does not
justify removing stores to source objects. Pointer cells retain full-width
uses. Typed source memory and compiled re-entry remain open.

[Analysis](analysis.md), [measurements](measurements.csv), [execution](execution.csv),
[cell widths](cell-widths.csv), [store decisions](normalizations.csv),
[clean comparisons](clean-cases.csv), [high-bit comparisons](high-bit-cases.csv),
[native controls](native.csv), [examples](selected-cases.csv) and [attempts](attempts.csv).
Compressed raw: `results/proto-continuation-byte-observations-20261012-01/`
(failed build) and `results/proto-continuation-byte-observations-20261012-02/`
(execution).

```sh
python3 experiments/proto/archive/loops/continuation-byte-observations/run.py --out results/<fresh-run>
python3 experiments/proto/archive/loops/continuation-byte-observations/extract.py \
  --raw results/proto-continuation-byte-observations-20261012-02 \
  --initial results/proto-continuation-byte-observations-20261012-01
```

Next compiler question: can storing carried bytes as bytes shrink the record
while preserving full-width pointer cells and independent verification?
