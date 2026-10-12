# Retaining only spill cells needed after a return

**Question.** Can a generic read-before-overwrite analysis remove temporary
spill cells from a compiled step's record, while retaining the source result
and read order under unchanged verifier limits?

**Setup.** Use the already measured `strpbrk` leaf and generic two-loop cut.
From each fresh/resumed entry, C++ walks the cut control flow and identifies
cells read before their next store. Keep those cells in the record; replace
the others with private local cells and use LLVM's standard register
promotion. Fresh native and stock-JIT KVM guests compare conservative and
smaller records at one/sixteen calls per entry on the same 1,961 inputs.
No whole-image run or product change.

**Result.** Nine of seventeen spill cells become registers. The described
and verifier-checked record shrinks **184 → 112 bytes**, a 39% reduction.
All four forms admit and all 7,844 native/BPF comparisons preserve their
result pointers, input arrays and 1,854,280 ordered byte reads, zero errors.

| Record | Calls per entry | BPF slots | JIT bytes | Processed instructions |
|---|---:|---:|---:|---:|
| Conservative | 1 | 180 | 978 | 266 |
| Conservative | 16 | 243 | 1,263 | 344 |
| Smaller | 1 | 164 | 846 | 243 |
| Smaller | 16 | 227 | 1,131 | 320 |

The step's IR load/store sites fall from 32/28 to 16/16. Both forms retain
zero step/group stack bytes. Step, reader and groups verify independently;
all processed limits remain 1,000,000. Call counts and pending returns are
identical for each paired input. The diagnostic map remains 19,520 bytes;
the record reduction is not a measured allocation reduction in this fixture.

**What it teaches.** Crossing an ordinary block boundary does not require
storage across a return. Promote cells only after analyzing every fresh and
resumed path: the nested header still needs cached values from the outer
header. Eight cells remain, four read on each resume phase. This is not a
minimum layout or a pointer-authority proof. Typed source memory, lifetime,
fault behavior and compiled re-entry remain open.

[Analysis](analysis.md), [measurements](measurements.csv),
[cell layout](layout.csv), [comparisons](cases.csv), [native controls](native.csv),
[examples](selected-cases.csv) and [attempt](attempts.csv).
Compressed raw: `results/proto-continuation-live-spills-20261012-01/`.

```sh
python3 experiments/proto/continuation-live-spills/run.py --out results/<fresh-run>
python3 experiments/proto/continuation-live-spills/extract.py \
  --raw results/proto-continuation-live-spills-20261012-01
```

Next compiler question: can cells share storage when their live intervals do
not overlap, including writes made while changing resume phase?
