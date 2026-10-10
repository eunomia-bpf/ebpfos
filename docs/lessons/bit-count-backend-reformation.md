# Bit-count IR returned to an unsupported backend operation

A correct bit-search identity can still fail after LLVM optimizes it back into a target operation the BPF backend cannot select. Zero-input behavior also differs between x86 bit-scan instructions and must survive any replacement.

## What happened

On 2026-10-02 [41f7136b](https://github.com/eunomia-bpf/ebpfos/commit/41f7136b) replaced a `ctlz` implementation of BSR with width-halving shifts/selects. The [whole bit-scan report](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/p-planner/bit-scan/summary.md) records LLVM 18.1.3 rejecting the earlier `__kfifo_init` lowering at `unimplemented opcode: 192`; both LLVM 18 and 19 emitted the replacement. The tied register value was retained for zero. A specialized stack-local FIFO executed twelve positive-size cases in real four-vCPU KVM; zero element count and general FIFO state were outside that result. Raw: `results/p-bsr-portable-20261002/{kfifo-*,kvm-18}/`; failed prior IR: `results/p-bsr-20261002/kfifo-*`.

On 10-03 [2f7ffde5](https://github.com/eunomia-bpf/ebpfos/commit/2f7ffde5) found the generated table still selecting `count_trailing_zeros` instead of an existing TZCNT KOperation. LLVM 18 selected unsupported `CTTZ_ZERO_UNDEF`. The [whole TZCNT report](https://github.com/eunomia-bpf/ebpfos/blob/2f7ffde5/experiments/p-planner/BUSYBOX-TZCNT.md) records a paired thirteen-row replay: 1→12 compiled, 0→2 stock admissions. The complete 999-root candidate was 248 compiled/80 admitted, with unrelated object movement reconciled separately. Raw: `results/p-tzcnt-20261003/{full,paired-changed}/`. These were synthetic load probes, not execution of those Linux bodies. TZCNT's tested replacement returns 64 for zero; the instruction requires BMI1 because older CPUs interpret its encoding as BSF, as recorded in [round 11](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/p-planner/koperations-round-11/summary.md).

U's [2026-10-10 timer-core check](../../experiments/u-imports/bit-iteration-20261010.md)
shows a related admission trap with successful code generation. Exact
population-count progress removed the original infinite-loop diagnostic, but
the stock verifier rejected jump complexity. A composed SWAR scan was
optimized back into a branch-tree scan, while O2 reconstructed `ctpop` and
removed the population count's redundant range mask. Emitted count ranges
reached 255; the next control hit 1,000,001 processed instructions. Both
candidate loads returned ENOSPC after filling their 8-MB logs; terminal
diagnostics survived. Neither admitted or executed, and the candidate was
discarded. Raw `results/u-bit-iteration-20261010.tar.gz` retains both optimized
units, objects and KVM logs; its adjacent CSV retains the exact failures.

## Root cause

The records identify unsupported selected bit-count operations and stale rule precedence. Inference: checking transformed IR or a short native fixture without the complete optimization/codegen order missed the final target operation.

## Options and trade-offs

A native bit-count KOperation is compact but requires matching source zero semantics, CPU support and an actual image binding. Ordinary shifts/selects expose arithmetic to stock verification and avoid a native service, at additional instruction cost; optimization must not reform an unsupported operation. Declaring zero undefined when Linux defines a result changes behavior. Today's C++ compiler can use faithful target arithmetic or a single-instruction KOperation, with unsupported cases retained; historical template-table precedence is retired. Neither two admissions nor twelve FIFO cases establishes full closure or performance.

## Decision and rule location

The BSR rule used portable arithmetic; the historical TZCNT row selected its reviewed operation. [Design Compilation and KOperations](../design.md) owns instruction semantics and configured input; [AGENTS.md](../../AGENTS.md) requires unchanged stock verification and honest evidence. General bit-count/source closure remains **open**.

## Notice it early

Test zero, top bits and tied outputs, then inspect IR after the entire optimization order and run real target codegen. Check the selected rule and CPU interpretation, not only the mnemonic or an intermediate IR expression.
