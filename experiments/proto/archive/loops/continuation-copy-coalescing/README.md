# Preferring shared storage for continuation copies

**Question.** Does assigning noninterfering copied values to the same cell
reduce emitted loads/stores while retaining the six-cell record?

**Setup.** Rebuild `strpbrk` with greedy storage allocation and with copy
preferences, each at one/sixteen step calls per entry. The C++ LLVM pass
prefers full-width copies first, then narrowing/widening transfers. It
retains every transfer operation and conversion and never joins interfering
cells. Fresh native and separate stock-JIT KVM guests run 1,961 inputs.
No whole-image run or product change.

**Result.** No further reduction. Both layouts use six carried cells and
six adapter words, **96 bytes** checked by the verifier. Both emit **12
record loads and 14 stores** in the 87-instruction step; IR sites stay 16/16.

| Allocation | Calls per entry | BPF slots | JIT bytes | Processed instructions |
|---|---:|---:|---:|---:|
| Greedy | 1 | 162 | 838 | 241 |
| Copy preferences | 1 | 162 | 838 | 241 |
| Greedy | 16 | 225 | 1,123 | 316 |
| Copy preferences | 16 | 225 | 1,123 | 316 |

All four admit with limits unchanged. All **7,844 comparisons** preserve
native pointer results, both arrays and **1,854,280 ordered byte reads**,
zero errors. Pending counts are unchanged.

**What it teaches.** Greedy allocation already shares the eligible pointer
copy. The extra byte transfer can share storage, but it still normalizes a
64-bit cell to eight bits. Its emitted load/mask/store remains. Storage
preferences alone give no gain on this fixture; removing normalization needs
an argument about which bits the compiled source observes. Typed source
memory and compiled re-entry remain open.

[Analysis](analysis.md), [measurements](measurements.csv), [transfers](transfers.csv),
[layout](layout.csv), [interference](interference.csv), [comparisons](cases.csv),
[native controls](native.csv), [examples](selected-cases.csv) and [attempt](attempts.csv).
Compressed raw: `results/proto-continuation-copy-coalescing-20261012-01/`.

```sh
python3 experiments/proto/archive/loops/continuation-copy-coalescing/run.py --out results/<fresh-run>
python3 experiments/proto/archive/loops/continuation-copy-coalescing/extract.py \
  --raw results/proto-continuation-copy-coalescing-20261012-01
```

Next compiler question: can source byte-width facts remove the coalesced
cell's normalization store while preserving results and read order even
when resumed cells contain arbitrary high bits?
