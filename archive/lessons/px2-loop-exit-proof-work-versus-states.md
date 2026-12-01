# An extra loop bound reduced processed work while increasing state counts

An extra constant bound can reduce processed verifier instructions while increasing retained states and emitted code. Treating any one of those counts as a general measure of a better loop lowering confuses separate costs. The [source comparison](../../experiments/proto/archive/loops/bpf-loop-bound-exit/analysis.md) measures them separately.

## What happened

On 2026-10-10, [1910951f](https://github.com/eunomia-bpf/ebpfos/commit/1910951f) published the control and its CSV extracts.

The [PX2 loop-bound/early-exit prototype](../../experiments/proto/archive/loops/bpf-loop-bound-exit/analysis.md)
compared `for (i=0; i<records; ++i)` with a constant-bounded 256-iteration
loop that breaks before the body when `i >= records`. Both use the same
source operation `records = (records_minus_one & 255) + 1`; body calls,
input tables and requested lengths match. Ordinary Clang 18.1.3/LLVM 18
BPF v3 and unchanged canonical Linux 7.1.8 stock verifier/JIT ran in one
one-vCPU KVM guest. No budget or verifier semantics changed.

Two loop forms combined with tree/unhinted target-0 guard/hinted guard
(probability 0.890625), each with inline/shared eight-step recurrences and
volatile stores. Body IR compiled once per style. Every length from 1 to
256 was checked for counts 0 and 112 and dominant targets 0 and 7.
All 12 loads admitted; 12,288 BPF and 2,048 separately run native C checks
matched an independent single-step oracle's 1,024 cases. Checks covered
sum, final observed value and unchanged input/length fields. They establish
bounded final-value agreement, not arbitrary Linux semantics, all stores,
faults or concurrent behavior. No execution timings were measured.

LLVM retained the source distinction: runtime entries have one loop
comparison; early-exit entries keep both constant and requested-length
comparisons. All pairs grew 47→51 ELF slots, 45→49 instructions,
nine→ten conditional branches and 242→274 JIT entry bytes. Call ordering
and relocation positions also changed. Inline complete programs grew
639→643 slots and 3,786→3,818 JIT bytes; shared grew 483→487 slots and
2,749→2,781 bytes. One more register is preserved in the machine prologue;
all 29 LLVM-reported BPF stack frames remain zero bytes.

| Style / dispatch | Processed runtime→early | Total states runtime→early | Peak runtime→early |
|---|---:|---:|---:|
| Inline / tree or guard | 35,511→34,891 | 2,197→2,434 | 156→215 |
| Inline / hint | 52,084→52,142 | 2,247→2,248 | 242→244 |
| Shared / tree or guard | 32,850→32,230 | 2,201→2,437 | 157→218 |
| Shared / hint | 49,423→49,481 | 2,250→2,251 | 242→244 |

For tree/guard dispatch, 620 fewer processed instructions coexist with
236/237 more total states and 59/61 more peak states. Maximum states per
instruction increase 26→29. With hinted dispatch, processed instructions
instead increase by 58; total states increase by one, peak by two, maximum
remains 31. The 1,000,000 processed-instruction limit is unchanged.

## Root cause

These counters measure different aspects of verification and need not move
together. The observed extra bound trades larger code/state counts for a
small processed-work reduction only in the unhinted source forms. It does
not establish lower verifier time, memory usage or execution cost; the
specific pruning cause was not isolated. The hint's processed-work penalty
increased from 16,573 to 17,251 per style, so the early exit did not recover
the preceding constant-length fixture's hint saving. All eight targets
remain in the loaded closure; profile weights supply no reachability proof.

The adjacent 17 CSVs total 569,243 bytes and retain every bounded match,
oracle result, source table/order, stock verdict, code count and proof delta.
Raw `results/proto-bpf-loop-bound-exit-20261010/` keeps full KVM output,
verifier logs and public code dumps compressed. An operand-free disassembly
parser bug undercounted pushes in the initial report; the
[separate parser lesson](px2-disassembly-operandless-lines.md) and correction
CSV preserve the repair. Native and JIT call/branch counts were unchanged.
No KVM rerun, product lowering rule, runtime speed or WK gain follows.

## Options and trade-offs

The runtime countdown emits smaller code and fewer states here, but processes 620 more instructions for unhinted dispatch. The explicit early exit adds one branch, 32 JIT bytes and a preserved register while reducing that processed work; hinted dispatch instead processes 58 more. Selecting either generically would extrapolate beyond this toy source. Preserving ordinary source optimization and comparing actual whole-program counters requires more analysis effort but fits faithful Linux lowering and stock budgets. Neither runtime performance nor verification time was measured, so no cost ranking follows. [Measured comparison](../../experiments/proto/archive/loops/bpf-loop-bound-exit/analysis.md).

## Decision and rule location

This remains a prototype, with no product loop rule selected. Current requirements remain in [CONTRIBUTING.md](../../CONTRIBUTING.md) and [design P3/P4/P6](../../docs/design.md); [implementation.md](../../docs/implementation.md) requires WK's changed-rule admissions and a representative differential test.

## Notice it early

Compare optimized IR, code size, all verifier counters and actual verdicts for the same captured length and body. Keep all lengths, unchanged input fields and the native oracle in view. A lower processed count alone does not establish lower state storage, cycles or closure gain. For a proposed Linux rule, test its termination and effects independently of this bounded fixture. [Control scope](../../experiments/proto/archive/loops/bpf-loop-bound-exit/analysis.md).

## Related lessons

[runtime-bound hint reversal](px2-runtime-bound-reversed-dispatch-proof-work.md),
[retained loop likelihood](px2-loop-branch-likelihood.md),
[trace counts versus proof work](verifier-trace-count-versus-total-work.md).
