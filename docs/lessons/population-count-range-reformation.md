# An exact source progress count lost its useful range in the final recipe

Replacing a mask-clearing loop with an exact progress count does not ensure the stock verifier will see a useful bound after optimization and code generation. An intermediate arithmetic identity or range mask can disappear while the emitted program still requires too much proof work.

## What happened

On 2026-10-10 [9243eb55](https://github.com/eunomia-bpf/ebpfos/commit/9243eb552810e67b2620892d78df078e026fcf7d) recorded and discarded a C++ candidate for `hrtimer_bases_first`. The [analysis and four-row CSV](../../experiments/u-imports/bit-iteration-20261010.md) cite `results/u-bit-iteration-20261010.tar.gz`. Baseline stock KVM rejects an infinite loop at instruction 68 after 151 processed instructions. Exact remaining-count progress changes 139→163 body instructions and reaches the 8,193-jump limit after 123,052 processed instructions. A second 169-instruction candidate adds a SWAR scan, but O2 reconstructs `llvm.ctpop.i32`, removes a redundant count-range mask and reforms a branch-tree scan; emitted count ranges reach 255. That candidate reaches 1,000,001 processed instructions. Both actual candidate syscalls return ENOSPC with saturated eight-MiB logs retaining those terminal diagnostics. Neither admits or executes; no product rule remains. LLVM 18.1.3, frozen WK `035509` plugins and canonical stock `2d3e88d9f` four-vCPU KVM are recorded.

## Root cause

The report directly identifies the final ctpop/range-mask and scan reformation. Inference: the source-derived progress fact was not represented in a form the verifier could use within its unchanged limits. This does not show incorrect runtime population counts or that every ctpop lowering fails; no candidate executed. Successful code generation and removal of the first diagnostic were insufficient evidence of admission.

## Options and trade-offs

Keeping the source loop is faithful and retains its known rejection. Exact count progress preserves source effects without a guessed iteration cap, but increases instructions and can leave state exploration expensive. Another faithful arithmetic representation would require checking its final optimized code and real stock admission, at compiler/proof effort and potentially different runtime cost. A branch-free intermediate expression alone supplies neither final code shape nor P6 timing. Runtime truncation, verifier-budget increases and bytecode repairs conflict with [Design P3/P4](../design.md). Discarding a scoped zero-gain candidate avoids maintaining a product rule that has no measured acceptance benefit; no performance comparison is claimed.

## Decision and rule location

The candidate is retained as experimental evidence and removed from the product. [Design Compilation and Verification](../design.md), [Implementation lane rules](../implementation.md) and [AGENTS.md](../../AGENTS.md) own faithful generic lowering, measured gains and unchanged stock semantics. The linked analysis retains the exact final recipe and failure scope; early missing-environment/matcher-API errors have an explicit local-logging limit.

## Notice it early

Inspect range-bearing IR after the complete recipe and the actual emitted arithmetic, not just the matcher output. Compare the independent body verdict, syscall errno, log completeness and proof-budget diagnostic. Preserve failed variants and do not count diagnostic movement as an admission gain.

## Related lessons

[Bit-count backend reformation](bit-count-backend-reformation.md), [zero-gain probes](zero-gain-probes.md), [pending jumps](px2-paired-byte-counter.md), [log capacity](px2-verifier-log-capacity.md), [guarded subtraction](guarded-subtraction-loops.md).
