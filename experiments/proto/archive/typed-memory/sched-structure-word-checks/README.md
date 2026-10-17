# Word bounds recovered from source structure layouts

## Question

Can a complete source structure layout select a missing word-index check
when earlier pointer-producer descriptions are unavailable, without granting
the pointer any type, trust, lifetime or write authority?

## Setup

Retain the 827-original scheduler comparison, WK062409Z/compiler `fab7fa73a`,
LLVM18.1.3/BPFv4 and image `4523b5a21be1`. Scan all 778 compiled units after
the preceding bounds/NULL composition. Keep the checked typed entry contracts
from the preceding prototype. Compare fresh ordinary KVM loads only for
roots whose real compiled members change. No whole-image batch.

The C++ [pass](check.cpp) matches a constant source structure GEP's complete
physical layout to the image BTF. It selects only an exact embedded 64-bit
word. Immediately before the original access, check `word_index != 0`.
The valid edge uses the same source pointer with index zero and performs the
original operation; the failure edge retains the preceding error/terminal
policy. There is no pointer annotation, saved state, loop cut or resume entry.
Every program receives ordinary BPF checking with unchanged limits.

## Result

**289/827 known admitted bodies, against 151 in the retained proof control.**
This step adds `wakeup_preempt_dl`, with no losses. Two checks in two originals
affect four linked test programs; all eight before/after KVM attempts finish.
Compilation remains 778; 346 bodies reject, 143 remain unexamined and 49
uncompiled. No complete affected program admits: after its successful body
check, `wakeup_preempt_dl`'s program refuses `__resched_curr`'s write.
[All 827 statuses](functions.csv), [named checks](named-checks.csv),
[analysis and compiler handoff](analysis.md).

The new body grows from 217 to 219 ELF BPF slots. No new timing or scheduler
source execution was run. Earlier same-image measurements of the actual
mask-load fragment give −0.303 to +0.625 ns in paired window averages, with
identical-code control differences of −0.303 to +0.313 ns. These are scoped
fragment measurements, not the new body's price or individual-call tails.
[Code](code.csv), [existing cost scopes](cost-scope.csv).

## What it teaches

A source field layout can select a bounds check even after pointer-producing
IR loses its description. The ordinary verifier must still establish the
actual pointer's safety. A guard supplies no object origin or write right.
The 23 host controls include wrong-layout, unknown-pointer, pointer-field,
partial-access, volatile/atomic and repeated-pass cases. Four writer
compiler diagnostics find zero new declarations; both loading tables remain
identical. Nothing enters product code or changes the checker/JIT.

Raw: `results/proto-sched-structure-word-checks-20261016-01/`.

```sh
python3 experiments/proto/archive/typed-memory/sched-structure-word-checks/run.py --out results/<fresh> --stage build
python3 experiments/proto/archive/typed-memory/sched-structure-word-checks/controls.py --out results/<fresh>
python3 experiments/proto/archive/typed-memory/sched-structure-word-checks/run.py --out results/<fresh> --stage shape
python3 experiments/proto/archive/typed-memory/sched-structure-word-checks/run.py --out results/<fresh> --stage authority
# For each arm: before, after
python3 experiments/proto/archive/typed-memory/sched-structure-word-checks/run.py --out results/<fresh> --stage prepare --arm <arm>
python3 experiments/proto/archive/typed-memory/sched-structure-word-checks/run.py --out results/<fresh> --stage load --arm <arm>
python3 experiments/proto/archive/typed-memory/sched-record-word-checks/writers.py --out results/<fresh>
python3 experiments/proto/archive/typed-memory/sched-structure-word-checks/report.py --raw results/<fresh>
```


After analysis and CSV push `cb3920faa`, the completed raw tree was retired
(4,258 files; 348,319,744 allocated bytes). Source and extracts remain.
[Removed paths and reader checks](retirement.md).
