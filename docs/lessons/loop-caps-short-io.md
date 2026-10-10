# Bounded lowering truncated valid Linux I/O

A compiler-imposed loop or byte cap can produce an admitted program that returns less work than native Linux for the same request.

## What happened

The 2026-10-02 [char large-read record](../history/toolchain-before-end-state/retired-takeover/experiments/modules/char/large-read-summary.md), raw `results/m3-char-large-boundary-20261002/`, records a 65,536-byte zero read returning 16,384 under a four-page lowering budget. Sixteen quanta repaired that tested case without raising verifier limits. A 131,072-byte request still returned 65,536 versus native’s full result and intentionally failed. These native-route experiments were later retired.

An earlier instance occurred on 2026-08-31: [f7e2b863](https://github.com/eunomia-bpf/ebpfos/commit/f7e2b863) limited iput retries to fit the then-request budget, leaving paths through atomic_dec_and_test, iput_final and eviction unfinished. The [September verifier model](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/docs/verifier-model.md) explicitly identifies the semantic loss. This was not merely short I/O: a cap could leave an inode reference outstanding. Current faithful continuation must retain that cleanup obligation; the retired cap is no fix for stock rejection.

The first recorded char mismatch preceded the large-read control: [05bc16f3](https://github.com/eunomia-bpf/ebpfos/commit/05bc16f3), October 1, raised the source provider from four pages/16,384 bytes to sixteen/65,536 after readv of 24,576 diverged. [a4f0b074](https://github.com/eunomia-bpf/ebpfos/commit/a4f0b074) then found the generated wrapper still had the old cap and repaired that second producer. The [whole contemporary differential status](https://github.com/eunomia-bpf/ebpfos/blob/a4f0b074/tools/difftest/STATUS.md) retains source-provider controls at `results/m3-char-difftest-{fix2,seed99}/difftest/console.log` and the generated-package failure plus retries at `results/omp-char-generated-20261001T192509Z/`. Both generated retries matched at seeds 7/300 and 99/500. Raising those caps did not repair the separate four-quantum clear_user lowering diagnosed October 2, or the later 131,072-byte wrapper boundary.

On 2026-09-03 [5502d326](https://github.com/eunomia-bpf/ebpfos/commit/5502d326c2f2ece4c2ae9c75ab5ae93094066b41) added a different cap in the C++ LLVM pass: an i32 loop-carried counter combined with the source condition, with a maximum of `min(256, 4096 / function_branch_count)` attempts. On exhaustion it takes the existing source exit before the next acquire call and state stores. Recognition required one direct Boolean condition call, a zero-success integer acquire call, a store-only success path, an exit avoiding the retry region and `llvm.loop.mustprogress`. The Python packager retained the resulting bounded BPF rather than restoring an unbounded backedge. Its host controls cover register and stack-spill counters, split latches, conflicting backedges and unchanged packaged bytes; they deliberately assert that the record has no `semantics_preserving` field. This patch provides source and fixture evidence, without a dedicated KVM completion comparison or a measured Linux workload result. Reusing an exit and retaining memory for a later retry do not themselves establish who performs that retry. [Complete implementation and controls](https://github.com/eunomia-bpf/ebpfos/commit/5502d326c2f2ece4c2ae9c75ab5ae93094066b41).

## Root cause

The source lowering and wrapper had incompatible caps. Inference: boundedness was achieved by changing externally visible progress rather than implementing the original operation in resumable steps.

The October 1 recurrence came from duplicated producers: repairing the diagnostic source-provider wrapper left the package generator's wrapper unchanged. The October 2 failure was then an additional cap inside source lowering. All three layers needed review; matching a small request did not exercise them. [October 1 repair](https://github.com/eunomia-bpf/ebpfos/commit/a4f0b074), [October 2 control](../history/toolchain-before-end-state/retired-takeover/experiments/modules/char/large-read-summary.md).

The September cap came from compiler branch counts, not a Linux limit on the work. Inference: the proof that an exit avoids the next effects was being asked to establish a stronger fact about completing or deferring those effects. The inspected recognizer identifies an integer zero result and stores; it does not establish the acquire operation's lock/resource contract or a later scheduler re-entry. `mustprogress` supplies no numeric attempt bound. [Actual recognizer and counter insertion](https://github.com/eunomia-bpf/ebpfos/commit/5502d326c2f2ece4c2ae9c75ab5ae93094066b41), [progress versus termination](timed-loop-truncation.md).

## Options and trade-offs

Increasing a source quantum fixes a finite tested range but is not general termination proof. Silent short results violate P4. Native fallback preserves oversized requests but fails the all-eBPF architecture. Compiled continuations can preserve partial progress, error and fault ordering at greater compiler/runtime effort and some re-entry cost. Stock budgets remain unchanged.

Keeping the inserted counter in both admitted and executed BPF avoids a byte mismatch but still changes when the operation returns. A real source-permitted unsuccessful try may return at its original condition; using a compiler deadline requires a separate argument that this return is allowed and pending work will be performed. Faithful compiled steps can retain the source condition, state, resources and eventual effects, at added analysis and re-entry cost, only at a legal OS context boundary. Treating every integer zero-success call as an acquisition contract is cheaper but supplies no lock/IRQ/RCU proof. The patch measured no performance advantage for any option. Today's [P4/P7 and Execution](../design.md) require those contracts with unchanged stock admission. [Historical cap](https://github.com/eunomia-bpf/ebpfos/commit/5502d326c2f2ece4c2ae9c75ab5ae93094066b41), [live-resource transport](continuation-live-resource-transport.md).

## Decision and rule location

[Design Execution](../design.md) requires bounded steps re-entered until completion; P4 preserves source behavior. [AGENTS.md](../../AGENTS.md) prohibits raising verifier budgets.

## Notice it early

Test just below, at and above every generated quantum. Compare return length, transferred bytes and faults after partial progress.

Run the same above-cap request through the actual generated output as well as the standalone provider. Trace every source and wrapper progress limit; one repaired producer is not evidence that the product path consumed the repair. [Generated-wrapper repair](https://github.com/eunomia-bpf/ebpfos/commit/a4f0b074).

For retries, hold the source condition true and let acquisition succeed for more than the compiler quantum. Check pending state, reference/lock ownership and actual later completion against separate native Linux; a source exit, a retained backedge and an executable flag alone cannot show completion. These are proposed discriminating controls, not experiments claimed by the historical fixture. [What that fixture actually checked](https://github.com/eunomia-bpf/ebpfos/commit/5502d326c2f2ece4c2ae9c75ab5ae93094066b41).

## Related lessons

[loop scalar range](loop-scalar-range.md), [native fallback](native-fallback.md), [copy in staging](copy-in-staging.md).
