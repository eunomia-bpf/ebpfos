# Execute the admitted watermark and XArray loop steps

**Question:** Do the previously admitted real `__zone_watermark_ok` and
`xas_find_marked` steps execute correctly through the stock BPF JIT, retaining
their record state and source object accesses?

**Setup:** The existing split bodies are retained byte for byte. A C++ LLVM
wrapper replaces their old load-only entries with private map storage for the
records, zone/list data or XArray/cursor data. Six objects admit on canonical
stock Linux in KVM. The existing NET-enabled test image executes them; results
are compared with the separate native guest records already published by the
[watermark](../../../../../archive/experiments/proto/archive/loops/zone-compiled-steps/README.md) and
[XArray](../xarray-compiled-steps/README.md) prototypes.

**Result:** All **45,864 watermark** and **4,320 XArray** completions match.
The **203,722 JIT entry calls** have zero measured status, record, fixture,
result, completion, invalid-phase or execution errors. All 53,170 pending
returns move the record to another map location and poison its old location.
XArray comparisons also check the entire cursor and every private tree byte.

**What it teaches:** Admission of these real loop cuts now has execution
evidence on live private storage. Address captures survive record movement;
cursor state survives re-entry. The old untrusted-read ABI and synthetic map
arguments still leave arbitrary kernel-object typing, lifetime, concurrency
and legal kernel-context re-entry unproved. This is no product rule or WK gain.

[Analysis](analysis.md), [admission counts](admission.csv), [completion counts](summary.csv),
[unchanged bodies](bodies.csv), [samples](samples.csv), [native records](native.csv),
[named checks](named-checks.csv), [attempts](attempts.csv), [guests](guests.csv).
Raw: `results/proto-pointer-loop-jit-20261011/`, compressed and retained.
The first attempt admits all six objects but executes none because obsolete
globals enlarge the map; that failure and its compiler-side repair are retained.

```sh
python3 experiments/proto/archive/loops/pointer-loop-jit/run.py --out results/<fresh-run>/final
python3 experiments/proto/archive/loops/pointer-loop-jit/extract.py --raw results/<fresh-run>/final --out /tmp/pointer-loop-extract
```

The runner reads the retained selected units, native objects and oracle records
named in `run.py`. Canonical IR/BTF/images are never copied; WK alone owns full
runs. C++ handles the LLVM entry transformation and libbpf execution; Python
handles orchestration and extraction. Native fixture definitions are reused
from the two committed prototypes, with their source snapshots retained in raw.
