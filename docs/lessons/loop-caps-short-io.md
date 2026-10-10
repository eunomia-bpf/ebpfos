# Bounded lowering truncated valid Linux I/O

A compiler-imposed loop or byte cap can produce an admitted program that returns less work than native Linux for the same request.

## What happened

The 2026-10-02 [char large-read record](../history/toolchain-before-end-state/retired-takeover/experiments/modules/char/large-read-summary.md), raw `results/m3-char-large-boundary-20261002/`, records a 65,536-byte zero read returning 16,384 under a four-page lowering budget. Sixteen quanta repaired that tested case without raising verifier limits. A 131,072-byte request still returned 65,536 versus native’s full result and intentionally failed. These native-route experiments were later retired.

An earlier instance occurred on 2026-08-31: [f7e2b863](https://github.com/eunomia-bpf/ebpfos/commit/f7e2b863) limited iput retries to fit the then-request budget, leaving paths through atomic_dec_and_test, iput_final and eviction unfinished. The [September verifier model](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/docs/verifier-model.md) explicitly identifies the semantic loss. This was not merely short I/O: a cap could leave an inode reference outstanding. Current faithful continuation must retain that cleanup obligation; the retired cap is no fix for stock rejection.

## Root cause

The source lowering and wrapper had incompatible caps. Inference: boundedness was achieved by changing externally visible progress rather than implementing the original operation in resumable steps.

## Options and trade-offs

Increasing a source quantum fixes a finite tested range but is not general termination proof. Silent short results violate P4. Native fallback preserves oversized requests but fails the all-eBPF architecture. Compiled continuations can preserve partial progress, error and fault ordering at greater compiler/runtime effort and some re-entry cost. Stock budgets remain unchanged.

## Decision and rule location

[Design Execution](../design.md) requires bounded steps re-entered until completion; P4 preserves source behavior. [AGENTS.md](../../AGENTS.md) prohibits raising verifier budgets.

## Notice it early

Test just below, at and above every generated quantum. Compare return length, transferred bytes and faults after partial progress.

## Related lessons

[loop scalar range](loop-scalar-range.md), [native fallback](native-fallback.md), [copy in staging](copy-in-staging.md).
