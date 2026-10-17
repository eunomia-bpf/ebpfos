# Store carried bytes at byte width

**Question.** Can packing the three carried bytes shrink the continuation
record while keeping pointer values full width and functions independently
verified?

**Setup.** A C++ LLVM pass uses the preceding observed-bit analysis, retains
six header words, places three aligned 64-bit pointer words next, then three
byte cells. It rewrites private byte loads/stores and describes the actual
layout for both step and group. Fresh native and separate BPF KVM guests
compare word/byte storage at one/sixteen calls per entry on 1,961 inputs,
with scratch initially zero or filled with `0xa5`. Guards are checked after
every invocation. No whole-image run or product change.

**Result.** The record shrinks **96 → 80 bytes**: 48 header bytes, 24 pointer
bytes, three carried bytes and five bytes of alignment padding. Both step
and group have the actual mixed layout in BTF and verifier-checked bounds.

| Storage | Calls per entry | BPF slots | JIT bytes | Processed instructions |
|---|---:|---:|---:|---:|
| Word | 1 | 159 | 824 | 228 |
| Byte | 1 | 148 | 761 | 207 |
| Word | 16 | 222 | 1,109 | 300 |
| Byte | 16 | 211 | 1,046 | 290 |

All four admit with unchanged limits. All **15,688 comparisons** preserve
native pointer results, both source arrays and **3,708,560 ordered byte
reads**, zero errors. All **1,994,108 guard checks** pass, including padding
beside the packed bytes. Pending counts match. The step has four byte loads
and five byte stores; pointer accesses stay 64 bits and aligned.

**What it teaches.** Source consumer widths can determine private storage
widths. Packing must change accesses and the described layout together, while
retaining full pointer values and their alignment. The diagnostic map stays
19,520 bytes, so this measures a smaller record, not total allocation savings
or cycle improvement. Typed source memory and compiled re-entry remain open.

[Analysis](analysis.md), [measurements](measurements.csv), [packing](packing.csv),
[actual BTF fields](btf-fields.csv), [execution](execution.csv),
[zero-scratch comparisons](zero-cases.csv), [filled-scratch comparisons](filled-scratch-cases.csv),
[native controls](native.csv), [examples](selected-cases.csv) and [attempt](attempts.csv).
Compressed raw: `results/proto-continuation-byte-storage-20261012-01/`.

```sh
python3 experiments/proto/archive/loops/continuation-byte-storage/run.py --out results/<fresh-run>
python3 experiments/proto/archive/loops/continuation-byte-storage/extract.py \
  --raw results/proto-continuation-byte-storage-20261012-01
```

Next compiler question: can the packed continuation be resumed from a
different record allocation while preserving captured source pointers,
results and read order in actual BPF execution?
