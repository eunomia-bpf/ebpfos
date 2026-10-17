# Sharing continuation cells using their live ranges

**Question.** Can spill cells share storage without overwriting values still
needed within an entry or after later resume-phase transitions?

**Setup.** Start with the preceding 112-byte `strpbrk` record. C++ adds
return-to-resume edges for liveness analysis, finds interfering cells and
assigns different storage to each interfering pair. Fresh native and stock-JIT
KVM guests compare distinct/shared cells at one/sixteen calls per entry on
1,961 inputs. A separate negative control shares cells based only on the
phase that directly reads them. No whole-image run or product change.

**Result.** Eight distinct cells use six shared cells, shrinking the actual
verifier-checked record **112 → 96 bytes**. All four correct forms admit and
all 7,844 comparisons preserve native pointer results, both input arrays and
1,854,280 ordered byte reads, zero errors. Pending-return counts are unchanged.

| Layout | Calls per entry | BPF slots | JIT bytes | Processed instructions |
|---|---:|---:|---:|---:|
| Distinct | 1 | 164 | 846 | 243 |
| Distinct | 16 | 227 | 1,131 | 320 |
| Shared by interference | 1 | 162 | 838 | 241 |
| Shared by interference | 16 | 225 | 1,123 | 316 |

The 80-byte phase-only control also admits. Three of its four small cases
return the wrong pointer; all four have different read traces. No read faults
or input writes occur. Its three conflicting pairs include a store that
overwrites an outer value before its last load. Step/reader/groups verify
independently, with all processed limits still 1,000,000.

**What it teaches.** A value can remain live through a phase that never
directly reads it. Storage allocation must also account for stores made
before an old value's last use. Immediate phase membership alone misses both.
The six-cell layout preserves this fixture's state; it is not a general
minimum or typed-pointer proof. Typed source memory, lifetime, fault behavior
and compiled re-entry remain open.

[Analysis](analysis.md), [measurements](measurements.csv), [cell layout](layout.csv),
[interference pairs](interference.csv), [correct comparisons](cases.csv),
[negative control](negative.csv), [native controls](native.csv),
[examples](selected-cases.csv) and [attempt](attempts.csv).
Compressed raw: `results/proto-continuation-slot-sharing-20261012-01/`.

```sh
python3 experiments/proto/archive/loops/continuation-slot-sharing/run.py --out results/<fresh-run>
python3 experiments/proto/archive/loops/continuation-slot-sharing/extract.py \
  --raw results/proto-continuation-slot-sharing-20261012-01
```

Next compiler question: can assigning the same cell to same-value copies
reduce emitted loads/stores while retaining the six-cell layout?
