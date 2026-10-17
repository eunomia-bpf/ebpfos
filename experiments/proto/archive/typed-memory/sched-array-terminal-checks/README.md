# Bounds checks where an integer error does not fit

## Question

Can fixed-array checks admit more scheduler functions when the function
returns void, a Boolean or a pointer? The earlier array prototype encodes
-ERANGE in a 32–64-bit integer result and skips these interfaces.

## Setup

Scan all 778 compiled units from the same 827-original WK062409Z cut,
compiler `fab7fa73a`, LLVM 18.1.3/BPFv4, unchanged image `4523b5a21be1`.
The C++ [pass](check.cpp) selects constant element addresses for an actual
fixed IR array of at most 64 elements. It clones the original access and its
metadata on each valid edge, joins a load result with a PHI, and continues
immediately after the access. There is no saved state or repeated source work.

The default edge uses the image's existing terminal instruction. It creates
no Boolean error value, NULL substitute or new calling convention. This is
an admission diagnostic, not a recoverable Linux error policy or proof that
the exit is unreachable. Existing integer-error cases remain with their
previous rule. Stack arrays and unknown extents remain excluded.

Both forms retain real compiled providers and the same diagnostic caller.
The control uses the preceding frozen inputs and is checked freshly. Raw ELF
identity is recorded; repeated code generation can reorder BTF IDs.
Only changed programs are reloaded in KVM; unchanged program witnesses are
reused. Canonical IR/BTF/images remain in place. No whole-image batch runs.

## Result

**272/827 bodies admit, unchanged: zero gains and zero losses.** The baseline
without inserted NULL/backedge passes remains 150/827. Compilation stays 778;
351 bodies reject, 155 remain unexamined and 49 remain uncompiled.

The new rule changes 18 reads in 12 units, producing 210 constant access
copies. Its 119 affected roots retain 15 ABI preparation failures per form;
104 programs per form get fresh KVM checks in four groups. Six changed bodies
have different first diagnostics, but none admits. The complete fresh before
statuses reproduce the preceding 827-row table.

`set_load_weight` reaches a missing task-field write permission; the existing
writer compiler derives zero rows before and after. Housekeeping reaches a
pointer-return restriction or another CPU-mask offset. Bounded table indices
also leave the loaded per-CPU offset values unbounded. The array selector does
not solve those facts. Source BPF slots grow 57→510 for `set_load_weight`,
79→169 for `update_rq_clock` and 20→40 for `housekeeping_cpumask`.

[All 827 originals](functions.csv), [counts](counts.csv), [new sites](sites.csv),
[changed bodies](changed-bodies.csv), [loads](loads.csv), [controls](controls.csv).

No new timing study runs. Earlier integer-error array fixtures add
0.625–1.875 ns/call in paired valid-case medians. Those fixtures do not measure
this terminal policy or any complete scheduler body. Here, function ELF slots
are measured as code size only. [Code](code.csv), [cost scope](cost-scope.csv).

## What it teaches

A failure edge must fit the interface. A Boolean cannot carry -ERANGE, and
returning NULL or returning early from a void function would silently change
the source's result or work. A terminal exit makes failure explicit in this
diagnostic, but still needs a production failure/cleanup policy. Bounds checks
also establish no pointer trust, lifetime or field-write permission.

[Short analysis and handoff for U/V/P/WK](analysis.md). All verifier checks and
limits remain unchanged. The retained image has the historical 2,048-function
cap; this experiment uses fewer than upstream's 256 functions per program.
No product/kernel/verifier/JIT change or runtime replacement is claimed.

```sh
python3 experiments/proto/archive/typed-memory/sched-array-terminal-checks/run.py --out results/<fresh> --stage build
python3 experiments/proto/archive/typed-memory/sched-array-terminal-checks/controls.py --out results/<fresh>
python3 experiments/proto/archive/typed-memory/sched-array-terminal-checks/run.py --out results/<fresh> --stage shape
python3 experiments/proto/archive/typed-memory/sched-array-terminal-checks/run.py --out results/<fresh> --stage prepare --arm after
python3 experiments/proto/archive/typed-memory/sched-array-terminal-checks/run.py --out results/<fresh> --stage prepare --arm before
python3 experiments/proto/archive/typed-memory/sched-array-terminal-checks/run.py --out results/<fresh> --stage load --arm after
python3 experiments/proto/archive/typed-memory/sched-array-terminal-checks/run.py --out results/<fresh> --stage load --arm before
python3 experiments/proto/archive/typed-memory/sched-array-terminal-checks/writers.py --raw results/<fresh>
python3 experiments/proto/archive/typed-memory/sched-array-terminal-checks/report.py --raw results/<fresh>
```


After analysis and CSV push `acaecd780`, the completed raw tree was retired
(5,543 files; 1,268,486,144 allocated bytes). Source and extracts remain.
[Removed paths and reader checks](retirement.md).
