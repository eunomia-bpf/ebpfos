# Word checks inside typed scheduler records

## Question

Can an explicit word-index check admit more scheduler bodies when the bitmap
is embedded in a record reached through an argument or a pointer field?
Earlier prototypes handled globals and complete one-word objects, excluding
these larger containing records.

## Setup

Freeze the same WK062409Z / `fab7fa73a` compiler, LLVM18.1.3/BPFv4 and image
`4523b5a21be1` as the [285-body composition](../sched-composed-checks/README.md).
Scan all 778 compiled units; retain the 49 compiler failures among the 827
originals. Both forms keep all seven previous rules and identical source
write declarations. Load only the affected linked programs afresh in KVM.

The C++ [pass](check.cpp) follows existing BTF layout descriptions on arguments,
constant addresses, pointer loads and compatible pointer selections. It finds
an exact eight-byte scalar subobject in a record. At the actual memory use,
check the original 64-bit logical word index against zero, then use a constant
zero word address. Resume immediately after the unchanged access; no state
is saved and no work repeats. Preserve widths, volatility, atomic order,
instruction operands, pointer tags and existing NULL checks.

Larger arrays, unions, padding, bitfields, partial accesses, unknown origins,
narrow indices and complete one-word roots are excluded. Layout discovery
adds no verifier pointer fact or permission. Integer interfaces use the
existing −ERANGE diagnostic policy; other interfaces use the image's existing
terminal operation. Neither is a production failure/cleanup policy.

## Result

**286/827 bodies admit, versus 285 before and 150 in the matched reference
without inserted NULL/backedge passes or prototype bounds rules.
One gain, zero losses:**
`sugov_should_update_freq`. Its volatile CPU-mask read becomes a constant
offset into the real `cpufreq_policy` record. Its ELF body remains 77 slots.

The new rule covers 19 accesses in 16 originals: five loads, one atomic update
and thirteen lowered memory instructions. Its 161 affected roots have the
same 15 interface preparation failures per form. The remaining 146 per form
receive **292 fresh ordinary KVM loads in six groups**. Complete programs
load 0→1 times. Every original control status reproduces the preceding table.
Compilation remains 778; 337 bodies reject, 155 are unexamined and 49 uncompiled.

All 186 final instruction-stat records retain the 1,000,000 limit, maximum
261 processed, with no truncated logs. Objects contain at most 58 functions.
Nineteen host shape controls pass. No original scheduler body executes and no
new timing run occurs. Prior check prices and whole PELT/native measurements
remain separately scoped in [the cost table](prior-check-costs.csv).

[All 827 originals](functions.csv), [counts](counts.csv), [sites](sites.csv),
[changed bodies and remaining refusals](changed-bodies.csv), [loads](loads.csv),
[ELF changes](code-deltas.csv), [body instructions](sugov-instructions.csv), [short analysis and compiler handoff](analysis.md).

## What it teaches

Carry the containing record's layout far enough to identify the exact bitmap
field. An index check can then replace variable address arithmetic without
changing the object or its rights. Three other bodies pass their old bounds
failure and stop at a non-writable destination. The frozen writer compiler
derives zero additional declarations; no permission is installed to hide that
failure. Source pointer/write facts remain separate compiler work.

The normal checker still checks every emitted program. No kernel, verifier,
JIT, budget or product change. The image has its historical 2,048-function
cap; these objects stay below upstream's 256 cap. This adds no real-entry,
BusyBox activation, whole-kernel or production integration count.

Raw evidence: `results/proto-sched-record-word-checks-20261016-01/`.

```sh
python3 experiments/proto/archive/typed-memory/sched-record-word-checks/run.py --out results/<fresh> --stage build
python3 experiments/proto/archive/typed-memory/sched-record-word-checks/run.py --out results/<fresh> --stage shape
python3 experiments/proto/archive/typed-memory/sched-record-word-checks/controls.py --out results/<fresh>
python3 experiments/proto/archive/typed-memory/sched-record-word-checks/run.py --out results/<fresh> --stage prepare --arm before
python3 experiments/proto/archive/typed-memory/sched-record-word-checks/run.py --out results/<fresh> --stage prepare --arm after
python3 experiments/proto/archive/typed-memory/sched-record-word-checks/run.py --out results/<fresh> --stage authority
python3 experiments/proto/archive/typed-memory/sched-record-word-checks/writers.py --out results/<fresh>
python3 experiments/proto/archive/typed-memory/sched-record-word-checks/run.py --out results/<fresh> --stage load --arm before
python3 experiments/proto/archive/typed-memory/sched-record-word-checks/run.py --out results/<fresh> --stage load --arm after
python3 experiments/proto/archive/typed-memory/sched-record-word-checks/report.py --raw results/<fresh>
```


After analysis and CSV push `c8363ba09`, the completed raw tree was retired
(6,742 files; 1,027,883,008 allocated bytes). Source and extracts remain.
[Removed paths and reader checks](retirement.md).
