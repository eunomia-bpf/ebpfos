# A read-only cast could erase a source null check

A verifier type conversion used to describe a dereference can change other observations if the compiler replaces every use of the original pointer. The cast's non-null result is not a proof that the source pointer was non-null.

## What happened

The complete [2026-10-06 pointer-read trial](../history/toolchain-before-end-state/v-native-read-trials/BTF-POINTER-READS.md) records `f0cb9129` replacing all uses of a pointer-field load with `bpf_rdonly_cast`. Review found that the stock non-null `PTR_UNTRUSTED` result could fold a later source null comparison. That host batch was discarded before any guest run. [c42ba29d](https://github.com/eunomia-bpf/ebpfos/commit/c42ba29d) limited casts to individual dereference addresses, retaining raw pointer values, null tests, returns, stores and branches. Eight host controls checked those properties; corrected matching-image KVM remained 21 admitted/791 emitted, with no new admissions. Raw: `results/v-btf-pointer-reads-20261006.tar.gz`, including the excluded initial variant. This lane did not rerun it.

## Root cause

The source report identifies a mismatch between the conversion's abstract non-null contract and the original pointer's observations. Inference: a description needed at one access was applied to the complete SSA value's lifetime.

## Options and trade-offs

Replacing all uses simplifies lowering but can change defined Linux null behavior. Casting only the justified access address requires use-specific compiler work and may repeat helper calls, but preserves the original observations. Recovering a genuinely existing pointer capability in SSA can avoid casts where a complete source protocol establishes it; metadata alone cannot do that. Arbitrary trusted casts or runtime fallback are excluded. Today's in-place typed-memory design still needs extent, lifetime and write authority; this retired read trial supplies none of them merely by preserving null checks. Performance requires actual emitted-code measurement.

## Decision and rule location

[Design P3/P4 and Verification](../design.md) require both stock admission and faithful observable source behavior. [AGENTS.md](../../AGENTS.md) forbids type-erasing repairs and unexecuted claims. The historical access-local correction is a compiler fact, not a new runtime admission rule.

## Notice it early

Compare raw pointer tests, numeric observations, stored values and returned values before and after lowering, including null inputs. Inspect all rewritten uses rather than only the dereference that first rejected.
