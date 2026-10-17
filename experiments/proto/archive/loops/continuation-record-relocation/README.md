# Resume packed steps from another record allocation

**Question.** Can the independently verified packed BPF step resume from
another allocated record while preserving captured source pointers, results
and byte-read order?

**Setup.** Two separate singleton BPF array maps hold 80-byte records. The
C++ LLVM entry looks up the selected record and calls the unchanged packed
step/group. The C++ controller compares fixed placement with alternating
maps after every pending return: copy the record, mark the old record invalid,
then resume from the new one. BPF reports the actual record address; the
controller checks each expected change and the inactive record. Source arrays
stay in one separate map. Fresh native and BPF KVM guests run 1,961 inputs
at one/sixteen calls per entry. No whole-image run or product change.

**Result.** Both objects admit with unchanged limits. All **7,844 comparisons**
preserve native pointer results, both arrays and **1,854,280 ordered byte
reads**, zero errors. All **486,761 relocations** use a different record address:
458,425 single-step and 28,336 grouped resumes. All 989,210 address comparisons
and 997,054 inactive-record checks pass.

| Calls per entry | Record bytes | BPF slots | JIT bytes | Processed instructions |
|---|---:|---:|---:|---:|
| 1 | 80 | 181 | 910 | 256 |
| 16 | 80 | 244 | 1,195 | 319 |

Fixed and moving cases use the same loaded program. Step/reader/groups verify
independently. The step retains 73 instructions, four byte loads and five byte
stores; source pointers stay full width.

**What it teaches.** Record-relative addresses must be derived from the
current checked argument; captured source addresses still refer to the same
source objects. Actual address checks and invalidating the old record distinguish
moving execution from merely copying bytes. The copy/re-entry controller is
native C++, so this does not establish a compiled continuation runtime,
CPU/context retention or typed source-pointer lifetime.

[Analysis](analysis.md), [measurements](measurements.csv), [execution](execution.csv),
[allocations](allocations.csv), [fixed comparisons](fixed-cases.csv),
[moving comparisons](moving-cases.csv), [native controls](native.csv),
[record layout](packing.csv), [actual BTF fields](btf-fields.csv),
[examples](selected-cases.csv) and [attempt](attempts.csv).
Compressed raw: `results/proto-continuation-record-relocation-20261012-01/`.

```sh
python3 experiments/proto/archive/loops/continuation-record-relocation/run.py --out results/<fresh-run>
python3 experiments/proto/archive/loops/continuation-record-relocation/extract.py \
  --raw results/proto-continuation-record-relocation-20261012-01
```

Next compiler question: can an independently verified BPF function copy the
packed continuation between these maps, replacing the controller's native copy
while preserving source pointers, results and read order?
