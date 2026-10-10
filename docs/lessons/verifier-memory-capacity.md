# Verifier state memory exhausted the compiler guest

A verification attempt can run out of guest memory before producing a complete verdict. Providing physical memory repairs the test infrastructure; it does not prove program safety or justify changing the stock verifier’s instruction budget.

## What happened

On 2026-10-01 commit `522f8519` changed compiler-guest RAM from 8 to 16 GiB and timeout from 600 to 900 seconds, reporting that this cleared an OOM at 516,970 peak verifier states. The same commit advanced the compiler kernel to `8c22fefe7`, which raised the processed-instruction limit from 1M to 4M. Under that modified limit the recorded run processed 2,674,105 instructions, then rejected `R2 invalid mem access scalar` at instruction 20334 (`errno=13`); it did not admit. Raw: `results/successor-gate-ab7bbbc2b-4M-20261001/kvm-compiler/stdout.log`. The retrospective separately records the later application gate failing before BusyBox execution. No experiment was rerun for this lesson. [October 1 change and evidence](https://github.com/eunomia-bpf/ebpfos/commit/522f8519), [successor retrospective](../history/successor-retrospective.md).

## Root cause

The contemporary report attributes the OOM to the aggregate verifier’s state footprint, and records the larger guest completing far enough to return a semantic rejection. It supplies no allocation-level diagnosis or measured bytes per state; attributing a particular allocation would be inference. Guest capacity, verifier proof budgets and log capacity are separate resources. [October 1 change and evidence](https://github.com/eunomia-bpf/ebpfos/commit/522f8519), [successor retrospective](../history/successor-retrospective.md).

## Options and trade-offs

More guest RAM and time can obtain a complete diagnostic while preserving source behavior and checker semantics, but consume shared capacity and increase run cost; available host capacity must support the allocation. Smaller genuine compilation units can reduce coupled analysis work, with compiler/linking effort and complete typed callee obligations. Raising the checker’s instruction budget changes the admission contract and is prohibited today. Treating OOM as admission or as a specific pointer rejection would invent evidence. Neither memory allocation nor finite state counts establish Linux equivalence, termination or native performance; today’s per-function/component compilation must still pass unchanged stock checks. [October 1 change and evidence](https://github.com/eunomia-bpf/ebpfos/commit/522f8519), [successor retrospective](../history/successor-retrospective.md).

## Decision and rule location

The historical RAM increase cleared the reported infrastructure frontier; the native successor route was subsequently retired. [AGENTS.md safety and execution evidence](../../AGENTS.md) owns unchanged verifier budgets and honest outcomes; [design Compilation and Measurement](../design.md) owns genuine compilation units and complete stock verdicts. This adds no new admission gate. [October 1 change and evidence](https://github.com/eunomia-bpf/ebpfos/commit/522f8519), [successor retrospective](../history/successor-retrospective.md).

## Notice it early

Record the guest memory allocation, actual checker limit, completed syscall outcome and raw failure separately. If no complete verdict exists, retain an incomplete measurement and inspect guest diagnostics rather than infer success from process exit or finite counters. Compare the actual checker identity before comparing admitted counts. [October 1 change and evidence](https://github.com/eunomia-bpf/ebpfos/commit/522f8519), [successor retrospective](../history/successor-retrospective.md).
