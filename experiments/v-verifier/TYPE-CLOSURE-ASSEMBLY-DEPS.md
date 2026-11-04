# Assembly callees survive source selection, 2026-10-07

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

The closure builder now discovers named assembly callees in the original
LLVM module before recursive function extraction. It retains their source
bodies, transitive dependencies and literal symbol references through native
optimization. The old selector omitted a body referenced only by assembly;
its native object had an undefined `hidden_callee`. The regression reproduces
that omission and checks the repaired argument and two-word state on
**200,000 paired host inputs, zero differences**.

The updated original Linux ordered-counter closure passes stock admission
and **2,048 paired four-vCPU KVM cases with zero return or forty-word state
differences**, against original Linux IR run in a separate native guest.
Canonical admission of that exact new object retains the entry, fixture,
`rcu_segcblist_init` and `rcu_segcblist_add_len`. These are repeated inputs
from the existing data pilot: confirmed totals stay **25 accepted/running
functions, eight traced, 44,096 pairs**. This adds no read-side or user-memory
pilot completion.

`assembly_dependencies.h` supplies the existing LLVM MC decoder as a reusable
C++ library. Actual instruction descriptors distinguish calls and branches
from emitted data. Symbol expressions and labels are copied while their MC
context is alive. Alternative-section calls remain dependencies. Local labels
stay local; register, memory, arithmetic-address and undefined-label transfers
need resolution. This analysis supplies dependency names, not an assembly ABI
or replacement instruction.

`closure_tool.cpp` follows each discovered function body, including its C
callees and storage initializers. Missing bodies stop selection. A non-C
calling convention needs explicit assembly binding: changing C-call metadata
cannot update the registers in a literal caller. The selected literal callees
are retained with `llvm.compiler.used`, so native LLVM optimization cannot
delete an otherwise unused body. Names are ordered deterministically.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: `results/v-assembly-closure-20261007/final-unit`, `results/v-rcu-ordered-count-machinedeps-20261007`, [results/v-assembly-deps-archives-20261007.json (record)](../../archive/history/data/v-assembly-deps-archives-20261007.json.md).

[Full technical record and rounds](../../archive/history/2026-10-10-v-verifier-rounds.md#type-closure-assembly-deps).
