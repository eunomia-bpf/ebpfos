# Moving a cold frame did not reduce this verifier's proof work

The [cold-error outlining prototype](../../experiments/proto/cold-error-outlining/README.md)
loaded and executed two source variants in unchanged stock Linux KVM on
2026-10-10. Outlining a 128-byte local array and two bounded loops reduced
the global worker's BPF frame from 128 to zero bytes and its JIT text from
137 to 55 bytes. The frame remained in the error callee; total JIT text grew
from 252 to 284 bytes. The smaller worker avoided private-stack pointer setup
on its hot branch, but retained its machine frame pointer.

With 4,096 inputs per entry, verifier processed-instruction totals were
49,427 and 49,445; both explored 596 states, with peak 589. The cold loops
were already inside an independently verified global worker, so another
function boundary did not reduce state exploration. Runtime rarity and an
LLVM unlikely hint did not exclude the cold path from verification.

All 606 timed batch sums matched the native arithmetic oracle. Hot and rare
paired differences had middle-half spreads across zero; no hot-path gain was
established. All-error execution slowed, but the penalty varied markedly
between the initial short-batch guest and the longer-batch guest. See the
[performance attribution lesson](performance-attribution.md). Raw:
`results/proto-cold-error-outlining-long-20261010/` and
`results/proto-cold-error-outlining-20261010/`.

Separate the claims: moving storage, reducing proof work, shrinking total
code and improving latency are different outcomes. This small control adds
no compiler rule or stock-admission gain for Linux. Compilation and P3/P6
remain in [design.md](../design.md); execution evidence in
[AGENTS.md](../../AGENTS.md).
