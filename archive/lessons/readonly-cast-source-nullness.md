# A read-only cast could erase a source null check

A verifier type conversion used to describe a dereference can change other observations if the compiler replaces every use of the original pointer. The cast's non-null result is not a proof that the source pointer was non-null.

## What happened

An earlier form appears on 2026-08-31 in [93aa89ce](https://github.com/eunomia-bpf/ebpfos/commit/93aa89ceee4021c62261a74756ff1fc3baa1cb00). The C++ read-only return analysis accepted direct null comparisons alongside typed GEP/load uses and saved each direct user. Its materializer inserted `bpf_rdonly_cast` immediately after the original call, then replaced that call operand in every saved user, including the null comparison. Thus recording `null_comparison_count` did not preserve the comparison's original operand. The host fixture had `if (backing)` and a separate writable consumer excluded from casting, but it checked emission and the writable exclusion rather than executing a null-result case. [Complete pass, fixture and consumer changes](https://github.com/eunomia-bpf/ebpfos/commit/93aa89ceee4021c62261a74756ff1fc3baa1cb00).

The pinned kernel [9af1b8eb verifier](https://github.com/eunomia-bpf/ebpfos-linux/blob/9af1b8ebf9876f9d275c4b2b590e20ef597de49b/kernel/bpf/verifier.c) models a struct cast result as `PTR_TO_BTF_ID | PTR_UNTRUSTED` without the maybe-null flag, while its fixup emits a register move that keeps the source bits. **Inference from those sources:** a later check of the cast may be pruned despite a possible zero original result. This is the same source-observation hazard later found in the October trial, not an independently executed August miscompile or newly recovered bad admission. The whole [August verifier-model note](https://github.com/eunomia-bpf/ebpfos/blob/7c891273f526ce18897ae5ca6e306958545bebdf/docs/verifier-model.md) records dev333's scalar return boundary and dev334 generation with KVM pending; its later stack/hash frontiers do not establish preservation of null behavior. No dedicated null-result KVM comparison accompanies the August patch.

The complete [2026-10-06 pointer-read trial](../history/toolchain-before-end-state/v-native-read-trials/BTF-POINTER-READS.md) records `f0cb9129` replacing all uses of a pointer-field load with `bpf_rdonly_cast`. Review found that the stock non-null `PTR_UNTRUSTED` result could fold a later source null comparison. That host batch was discarded before any guest run. [c42ba29d](https://github.com/eunomia-bpf/ebpfos/commit/c42ba29d) limited casts to individual dereference addresses, retaining raw pointer values, null tests, returns, stores and branches. Eight host controls checked those properties; corrected matching-image KVM remained 21 admitted/791 emitted, with no new admissions. Raw: `results/v-btf-pointer-reads-20261006.tar.gz`, including the excluded initial variant. This workstream did not rerun it.

## Root cause

The August use walk classified null comparisons as acceptable observations but then rewrote them with the dereference description. A type/extent label and a count of null uses do not prove the call cannot return zero. The writable negative control answered a different question: whether that consumer received the cast. [Actual use analysis and replacement loop](https://github.com/eunomia-bpf/ebpfos/commit/93aa89ceee4021c62261a74756ff1fc3baa1cb00).

The source report identifies a mismatch between the conversion's abstract non-null contract and the original pointer's observations. Inference: a description needed at one access was applied to the complete SSA value's lifetime.

## Options and trade-offs

Keeping the original call result for comparisons and using a cast only at a justified load address costs use-specific LLVM analysis and potentially additional emitted calls; it preserves defined source null observations while leaving pointer lifetime/authority as separate obligations. Replacing every use is simpler and can let verification see the wrong branch behavior. Inlining a real pointer projection may expose source facts at code-growth cost, but its remaining reloads and null paths still need checking. No August speed comparison or full closure admission supports either choice. These are current compiler obligations under [P2–P4/Verification](../../docs/design.md), rather than authorization to revive the old cast/arena route. [Historical scope](https://github.com/eunomia-bpf/ebpfos/commit/93aa89ceee4021c62261a74756ff1fc3baa1cb00).

Replacing all uses simplifies lowering but can change defined Linux null behavior. Casting only the justified access address requires use-specific compiler work and may repeat helper calls, but preserves the original observations. Recovering a genuinely existing pointer capability in SSA can avoid casts where a complete source protocol establishes it; metadata alone cannot do that. Arbitrary trusted casts or runtime fallback are excluded. Today's in-place typed-memory design still needs extent, lifetime and write authority; this retired read trial supplies none of them merely by preserving null checks. Performance requires actual emitted-code measurement.

## Decision and rule location

[Design P3/P4 and Verification](../../docs/design.md) require both stock admission and faithful observable source behavior. [CONTRIBUTING.md](../../CONTRIBUTING.md) forbids type-erasing repairs and unexecuted claims. The historical access-local correction is a compiler fact, not a new runtime admission rule.

The August all-user replacement is retired and supplies no null-case equivalence result. General preservation of nullable source pointers through faithful compilation remains **open** under [Design P4](../../docs/design.md); the October access-local correction is scoped evidence, not proof for every return or field load. [Historical source](https://github.com/eunomia-bpf/ebpfos/commit/93aa89ceee4021c62261a74756ff1fc3baa1cb00).

## Notice it early

Compare raw pointer tests, numeric observations, stored values and returned values before and after lowering, including null inputs. Inspect all rewritten uses rather than only the dereference that first rejected.

The [scheduler selector cost prototype](../experiments/proto/archive/performance/sched-selector-body-cost/analysis.md) finds another source-observation hazard in the retained RT object: first/root/last selectors compute a nullable container result, but a terminal NULL-use guard precedes that select. Linux returns NULL for an empty tree. Exact retained IR/source readback is compressed in `results/proto-sched-selector-body-cost-20261015-01/empty-source-readback.txt.gz`; no empty-tree KVM case was executed or claimed. Nonempty timing/oracle matches do not cover that path. Preserve source guards and nullable results when checking pointer arithmetic; the delayed-iterator optimization deliberately leaves the existing failure unchanged for V to repair.

The October17 RT [mutex_spin_on_owner runtime fault](../../experiments/rt-live/runtime-fault-analysis.md) repeats the source-observation problem as a premature terminal guard:the offered lowered IR checks nullable ww_ctx before a speculative field GEP and before the original conditional use. Both real switched KVM guests fault at JIT+0x57 with native RDX=0. This does not establish a layout mismatch or justify deleting verifier checks. Keep source NULL observations and address-use control flow together;withhold the exact failed object and count no successful rollback for a fatal guest. The cold recorder accepts only the first faulting BPF symbol with one unique offered object;ambiguous versions remain errors. The compiler repair is still open.

The October17 RT [corrective compiler replay](../../experiments/rt-live/null-placement-analysis.md) sinks single-use nonzero GEPs to their consuming instruction before guard placement,leaving PHI-edge/shared/same-block addresses unchanged. The before object exactly matches the prior real mutex fault.22 host controls pass;the after body records8966 real compiled entries against7088 native observations with no final fault,while original memory/call checks remain. Root JIT99→90 instructions,not measured nanoseconds. The before kernel fault still invalidates its guest even though the controller reports one physical entry restoration:caller-held resources and state are not undone by restoring instructions. Multi-use/pure arithmetic NULL cases and general exception recovery remain open.

The [seventh WK entry intake](../experiments/wk-whole-kernel/ready-entry-round7/analysis.md) re-executes the already recorded `will_become_orphaned_pgrp` object SHA256 `067e0104…`. The first faulting RIP is that JIT body at+0x1ab;the compiled guest exports neither complete workload nor rollback. [Fault extract](../experiments/wk-whole-kernel/ready-entry-round7/initial-runtime-fault.csv) and compressed serial retain0 credit. WK's wrapper omitted RT's existing `--runtime-failures` argument. It now passes a compressed index materialized from the committed actual-failure CSV and preserves scoped additions,so retiring the producer's raw tree cannot lose the known exclusion. This is a shared-runner integration repair,not a function-name exception or a repaired nullable transformation. The existing hash filter permits changed objects to be checked normally. No verifier or source NULL condition is weakened.

The [October19 entry replay](../experiments/v-verifier/ENTRY-NULL-DEPENDENCIES-20261019/analysis.md)
reproduces a later loss of the same control dependency: LLVM18 code generation
hoists base+1/base+706 above the NULL guard in two real entry bodies. Stock
BPF passthrough identities leave both rejected root instruction streams
unchanged. Empty tied-register identities at address construction retain
the checked path instead: both entries verify and link, with130 compiled
VT palette calls and matching separate-native ioctl output. The identity
grants no pointer fact and emits no machine operation; existing NULL and
offset checks remain. Two other class members still lack native patch sites.
Raw: `results/v-entry-null-20261019/`; the adjacent CSVs retain exact input,
plugin, code and verdict identities. This is a scoped compiler repair, not a
whole-image admission count or a measured cycle saving.
