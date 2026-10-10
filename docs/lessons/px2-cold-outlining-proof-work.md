# Moving a cold frame did not reduce this verifier's proof work

Moving an error path into a separate function can shrink the hot function's local frame without reducing total verifier state exploration or total generated code. Runtime rarity cannot justify skipping a reachable cold path during static verification.

## What happened

[4a2077ef](https://github.com/eunomia-bpf/ebpfos/commit/4a2077ef), the [cold-error outlining prototype](../../experiments/proto/cold-error-outlining/README.md),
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

## Root cause

The loops already belonged to an independently verified global worker. Adding another global boundary moved their frame but left the same reachable state exploration. An LLVM unlikely hint describes expected execution frequency; it does not establish that a verifier path is unreachable.

## Options and trade-offs

Keeping the path inline avoids a second call and retains source behavior, but keeps the worker's 128-byte local frame. Outlining retains behavior in the tested control and removes that local storage; it adds a callee and grows total JIT text by 32 bytes. It is straightforward compiler work, with neither a measured hot-path gain nor reduced proof states here. Skipping the cold path would miscompile valid errors and violate stock verification. Choosing global or caller-context verification for real Linux functions needs a prototype and closure argument; this control cannot predict that gain. These trade-offs fit [Design P3/P4/P6](../design.md).

## Decision and rule location

Separate the claims: moving storage, reducing proof work, shrinking total
code and improving latency are different outcomes. This small control adds
no compiler rule or stock-admission gain for Linux. Compilation and P3/P6
remain in [design.md](../design.md); execution evidence in
[AGENTS.md](../../AGENTS.md).

## Notice it early

Compare each function's frame with the complete call tree's code and stack, inspect processed instructions and states, and exercise the cold path. Use paired measurements across hot, rare and all-error inputs; retain timing spreads and the changed batch recipe.

## Related lessons

[Call-live spills](px2-call-live-value-spills.md), [zero-stack machine frames](px2-jit-zero-stack-frames.md), [performance attribution](performance-attribution.md), [per-function compilation](per-function-compilation.md).
