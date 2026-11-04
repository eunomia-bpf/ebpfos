# One linked set and one publication boundary

Question: can RT publish the whole WK-admitted scheduler object at one
quiescent point, keeping direct calls and one TSC clock for native/BPF timing?

Setup: borrow RT's prepared object containing the135 admissions from WK's
completed `093420Z` scheduler table. Combine its135 load-only callers into
one entry, preserving all source bodies, argument contracts and checks.
Separately link the63 previously measured scalar scheduler bodies into one
normally checked object, with two resident versions and four concurrent callers.
Native and compiled timing use ordered TSC reads on pinned CPU0, with the
same kernel and2200000kHz TSC in both separate KVM guests.

Result: **the whole135-member object still refuses admission and was never
published**. Image-local instruction IDs initially stop it before any proof.
Rebinding79 uses of five existing operations to RT's image advances it to a
real caller failure: map storage passed to `update_rq_avg_idle` where a typed
kernel object is required, after297 processed instructions. The earlier entry
layout reaches the same class at `calc_global_load_tick` after601.

The publication mechanism passes on the **63-body scalar subset**: two
linked objects each admit with65 functions (63 source bodies, one fixture
marker, one root),64 independent global checks and2134 processed instructions.
All63 source bindings are active together. Four callers park once per switch,
after complete batches; all64 bindings, including the marker, are patched
before any caller resumes. A held old enclosing call prevents publication.
Both compiled publications take10.57–11.21ms to patch, outside the call path.
All477792 timing windows match native results. Workers additionally complete
130550616 source calls with zero result or enclosing-generation mismatches.

What it teaches: direct calls scale to a linked set without per-function
activation work. Admission of individual bodies does not establish a valid
linked caller. The135-body target remains blocked;63 fixture bindings give
**no real Linux-entry replacement credit** or general kernel quiescence proof.

[Analysis](analysis.md), [exact RT handoff](handoff.md),
[full135-member selection](whole-cohort.csv), [whole-object refusals](whole-admission.csv),
[relocations](relocations.csv), [scalar admissions](admission.csv),
[publication times](switches.csv), [per-call medians/tails](latency.csv),
[native contrasts](body-comparison.csv), [paired contrasts](differences.csv),
[call instructions](call-shape.csv), [BTF repair](btf-metadata.csv), [checks](checks.csv), [worker results](status.csv).

Raw: `results/proto-sched-set-binding-20261015-01/`. Compressed receipts retain
all failed attempts, exact inputs, BTF/JIT diagnostics, per-window samples,
module/controller binaries, disassembly and guest output. No kernel/product
code, verifier budget or JIT changes; no whole-image batch. Images, canonical
IR and BTF are borrowed in place.

```sh
python3 experiments/proto/archive/native-abi/sched-set-binding/run.py --out results/NEW --stage build
python3 experiments/proto/archive/native-abi/sched-set-binding/run.py --out results/NEW --stage load
python3 experiments/proto/archive/native-abi/sched-set-binding/run.py --out results/NEW --stage scalars-build
python3 experiments/proto/archive/native-abi/sched-set-binding/run.py --out results/NEW --stage native
python3 experiments/proto/archive/native-abi/sched-set-binding/run.py --out results/NEW --stage compiled
```

`build` consumes RT's prepared `load-component.bc` and matching image BTF;
`scalars-build` extracts only the63 selected derived units/native oracle objects
from the pushed preceding study's compressed archive. Recreate `work/input.bc`
from retained `rt-load-component.bc.gz` to replay this exact full selection.
The runner prints attempt labels. The report defaults to this run's final
`05-native`, `09-compiled`, `11-load` and `10-build`; pass actual labels through
`--native`, `--compiled`, `--whole`, `--whole-build` on a fresh run. It also
retains the historical `03-load` receipt when present. Reporting does not
launch another guest. Keep the exact image available for a comparable rerun.
