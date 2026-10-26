# Bounded lowering truncated valid Linux I/O

The [October26 verifier-state review/CSVs](../../experiments/u-imports/loop-state-20261026/analysis.md) finds a precondition-ordering error in the optional E candidate. `iter_active_depths_differ()` indexes current frames and stack slots using the old state's layout; the existing `states_equal()` checks frame/call-site and stack compatibility. The candidate called the helper first. Reordering the conjunction establishes those preconditions before inspection, as the original infinite-loop check already does. This is a source-review finding; no crash is claimed. The existing load/execution controls are replayed separately, and the conditional argument lives in the protocol-loop idiom note. The shared kernel, compiler and verifier budgets remain unchanged.

The [October26 source-module comparison/CSVs](../../experiments/u-imports/loop-inputs-20261026/analysis.md) extends the progress counterexample beyond the loop body. Changing a global list initializer to a self-cycle leaves the function's instructions identical, so the preceding E tool still assigns the contract; the effects checker allows the read-only change too. A changed independent producer also escapes a body-only comparison. The repaired optional compiler compares the complete supplied source module, including initializers and helper/producer bodies, and refuses changed modules carrying existing E tags. It conservatively withholds unrelated edits and does not establish the native protocol's progress or external bindings. Nine controls reproduce the old decisions and check the repair; all 20,965 prepared functions and both frozen lists retain, with bitcode byte-identical to the preceding E image. An initial repeated-preparation refusal came from debug rebasing's distinct copies of literal loop hints; normalizing only those literal hints in the comparison copy retains their values and leaves emitted metadata unchanged. No changed or infinite body was executed, and no new admission is claimed.

The [October26 source protocol contract/CSVs](../../experiments/u-imports/loop-contracts-20261026/analysis.md) exposes a complementary progress obligation. The source-effects checker allows an ordinary pointer walk to change from `next` to `alternate`: it changes no shared writes, but an alternate self-link can loop where the original next-link reaches NULL. This is a host source-containment decision and a source counterexample, not an executed Linux failure. The E compiler therefore requires an explicit original input and conservatively retains the native progress assumption only for the unchanged complete source body; it refuses a changed body carrying an old E tag. All four progress/effects controls pass. This can withhold harmless edits, and does not prove native termination, but prevents effect containment from silently supplying it. Runtime instructions and verifier budgets are unchanged.

The October17 [source-frame regression/CSVs](../../experiments/u-imports/returning-source-frames-20261017/analysis.md)
shows why complete iteration counts and equal effects still do not establish
the source result. A generated returning group exposes its own caller frame:
all100 native KVM controls complete with the wrong caller-range result while
the effects match. Preserve the logical frame or refuse explicit frame,
return-slot and saved-stack dependencies before cloning, including selected
children and reused implementations. The valid BPF object remains exact and
2,048 native/BPF records match; real fault/exhaustion/cleanup acceptance and
new replacements remain open. The compiler mechanism stays in the existing
[constant-loop-counts idiom](../idioms/constant-loop-counts.md).

The October17 [returning-source binding repair/CSVs](../../experiments/u-imports/retry-source-bindings-20261017/analysis.md)
adds a separate completion counterexample:cloning a weak callee bypassed the
native linker's selected definition. All100 native KVM controls completed
with a different result. A retained parent alone is insufficient when reuse
skips its child graph;the first repair's negative control exposed that path.
Require retained source and forwarding definitions throughout the selected
graph before emission or reuse. The final2,048 native/BPF fixture pairs match
and valid BPF bytes remain exact,but real fault/exhaustion/cleanup acceptance
and new kernel replacements remain0. The compiler rule stays in the existing
[constant-loop-counts idiom](../idioms/constant-loop-counts.md).

The October17 [loop pointer-origin repair/CSVs](../../experiments/u-imports/loop-pointer-origins-20261017/analysis.md)
separates the first list-head iteration from later loaded nodes without
substituting pointers or weakening their stores. LLVM peeling requires
loop-simplify form, current analyses and LCSSA; omitting them first crashed
the diagnostic or left non-dominating exit uses. Four real wait-queue bodies
then admit and nine existing admissions remain byte-identical. Host event
streams preserve33,411 complete walks, but this is not an exhaustion proof:
making the first iteration explicit changes when the existing backedge
budget is charged by one source iteration. Keep complete retry/loop
acceptance open until actual faults, suspension, nested calls, partial
effects and native cleanup are checked.

The October14 [finite-reader comparison/CSV](../../experiments/u-imports/finite-readers-20261014/analysis.md)
retains the complete source count after ordinary loads become independently
checked calls. Inspect the real single-load body rather than requiring its
memory-analysis attributes; retain the caller's progress and nonsynchronization
premises. Inline iterators can preserve pointer and NULL returns directly.
The complete71-function group gains seven bodies/four full loads, and one
remaining regression body passes. All2,048 final pointer/NULL scan records
match separate native Linux; memory contracts and allocator field nullability
remain independent stops. No source cap or new annotation is introduced.

A compiler-imposed loop or byte cap can produce an admitted program that returns less work than native Linux for the same request.

[The callback regression/CSV](../../experiments/u-imports/callback-buffer-regression-20261013.md)
shows a related proof loss without a source cap: outlining hides the original
writer extent, then an independent saved record loses the counter's range.
`tnum_sbin` first rejects nullable arithmetic at79; retaining its65-byte
contract exposes an unbounded index. A local initialized step still rejects
at95 because callback analysis widens scalars. Exact private encoding of the
source intervals1..64 and0..63 retains all64 iterations and admits at166;
2048 complete calls match separate native Linux. This changes private saved
integers, not source fields or iteration limits. Allocator publication and
outer restart remain open. The compiler rule stays in [constant-loop-counts.md](../idioms/constant-loop-counts.md).

The October14 [complete read-loop regression check/CSV](../../experiments/u-imports/loop-reader-regressions-20261014/analysis.md) finds ten lost bitmap admissions after an earlier ABI pass outlines ordinary reads and conservatively widens memory attributes. Inspecting the real reader bodies restores the existing source bound without reverting the ABI order or supplying a work cap. All sixteen U losses and five V controls are checked together; ten complete loads recover, and 2,048 bitmap/clump executions match separate native Linux. Five unrelated U budget losses remain. The rule stays in the existing idiom document.

## What happened

The [October22 short-source-loop report/CSV](../../experiments/p-asm-files/short-source-loops-20261022/analysis.md) finds finite loops with 3–510 proved backedges left below an 8,192-backedge representation cutoff. Removing that selection cutoff reuses the existing LLVM ScalarEvolution bound and iterator lowering, preserving source exits and effects; unknown and zero-backedge loops remain unchanged. Twelve paired relinks gain two complete closures without losses, and 8,192 separate native/eBPF KVM comparisons of the original Linux functions match returns and all controlled bytes. Neither an object size nor a verifier budget supplies these loop bounds.

The October13 [two-core bitmap check/CSV](../../experiments/u-imports/core-loop-progress-20261013.md)
uses source progress together with a complete modular-state proof, rather
than a chosen scan size. An odd w-bit counter repeats after2^w states;
ordinary unchanged reads and no observable loop operations make that repeat
an infinite suffix, excluded by the actual source progress contract. The
compiler refuses volatile/atomic reads, writes, non-debug calls and absent
progress. Full16-bit host periods and2,048 separate-native pairs support the
implemented shape; invalid/racing memory and arbitrary retry loops gain no
bound. The original bitmap and clump caller admit; allocator metadata and
outer restart remain open. The rule and exact limitations live in
[constant loop counts](../idioms/constant-loop-counts.md); this is not a
general numeric guarantee from `mustprogress` alone.


The October 13 [counted-byte-search prototype](../../experiments/proto/archive/loops/memchr-verified-steps/analysis.md)
repeats the distinction in a diagnostic controller rather than a source
lowering. Its first single-call driver stops 24 long requests after 4,096
pending entries, then reports 88 error fields when it checks their records
as complete. The source result sentinel, input and access checks remain
unchanged; the sixteen-call form completes all 1,226 requests. Raising only
the driver's ceiling to 32,768 completes 2,452 comparisons and 500,752 ordered
reads with zero errors. Native evidence is reused; BPF executable sections
and relocations are identical. A full miss saves count zero at its final
backedge and completes at the next header without another read. Pending
status, not the work counter or driver ceiling, determines whether completion
has occurred. Raw `results/proto-memchr-20261013-01/` and `-02/` retain both
attempts. Linux source work and verifier limits are unchanged.


The 2026-10-02 [char large-read record](../history/toolchain-before-end-state/retired-takeover/experiments/modules/char/large-read-summary.md), raw `results/m3-char-large-boundary-20261002/`, records a 65,536-byte zero read returning 16,384 under a four-page lowering budget. Sixteen quanta repaired that tested case without raising verifier limits. A 131,072-byte request still returned 65,536 versus native’s full result and intentionally failed. These native-route experiments were later retired.

An earlier instance occurred on 2026-08-31: [f7e2b863](https://github.com/eunomia-bpf/ebpfos/commit/f7e2b863) limited iput retries to fit the then-request budget, leaving paths through atomic_dec_and_test, iput_final and eviction unfinished. The [September verifier model](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/docs/verifier-model.md) explicitly identifies the semantic loss. This was not merely short I/O: a cap could leave an inode reference outstanding. Current faithful continuation must retain that cleanup obligation; the retired cap is no fix for stock rejection.

The complete August 31 [compiler/consumer patch](https://github.com/eunomia-bpf/ebpfos/commit/f7e2b86387ef59b61793e89705ec46061d617fcc) shows how that cap was chosen and applied. C++ counted branches in the consumer and the state-transition functions selected for inlining, then chose `min(256, 4096 / branch_count)`. The historical [verifier-model note](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/docs/verifier-model.md) reports 69 branches and 59 retries. For a conditional latch, the pass combined the original condition with counter availability; for an unconditional latch, it redirected exhaustion to the unique void-return block. The host fixture asserts the formula, the `return-with-successor-owned-object-retained` description, inserted SSA names and the emitted immediate. Those assertions demonstrate the intended transformation, not completed reference release or an executed continuation. The inspected patch names no dedicated KVM completion comparison. Moving the cap into LLVM made the emitted counter explicit; it did not make 59 attempts a Linux semantic limit. [Whole patch and controls](https://github.com/eunomia-bpf/ebpfos/commit/f7e2b86387ef59b61793e89705ec46061d617fcc).

The first recorded char mismatch preceded the large-read control: [05bc16f3](https://github.com/eunomia-bpf/ebpfos/commit/05bc16f3), October 1, raised the source provider from four pages/16,384 bytes to sixteen/65,536 after readv of 24,576 diverged. [a4f0b074](https://github.com/eunomia-bpf/ebpfos/commit/a4f0b074) then found the generated wrapper still had the old cap and repaired that second producer. The [whole contemporary differential status](https://github.com/eunomia-bpf/ebpfos/blob/a4f0b074/tools/difftest/STATUS.md) retains source-provider controls at `results/m3-char-difftest-{fix2,seed99}/difftest/console.log` and the generated-package failure plus retries at `results/omp-char-generated-20261001T192509Z/`. Both generated retries matched at seeds 7/300 and 99/500. Raising those caps did not repair the separate four-quantum clear_user lowering diagnosed October 2, or the later 131,072-byte wrapper boundary.

On 2026-09-03 [5502d326](https://github.com/eunomia-bpf/ebpfos/commit/5502d326c2f2ece4c2ae9c75ab5ae93094066b41) added a different cap in the C++ LLVM pass: an i32 loop-carried counter combined with the source condition, with a maximum of `min(256, 4096 / function_branch_count)` attempts. On exhaustion it takes the existing source exit before the next acquire call and state stores. Recognition required one direct Boolean condition call, a zero-success integer acquire call, a store-only success path, an exit avoiding the retry region and `llvm.loop.mustprogress`. The Python packager retained the resulting bounded BPF rather than restoring an unbounded backedge. Its host controls cover register and stack-spill counters, split latches, conflicting backedges and unchanged packaged bytes; they deliberately assert that the record has no `semantics_preserving` field. This patch provides source and fixture evidence, without a dedicated KVM completion comparison or a measured Linux workload result. Reusing an exit and retaining memory for a later retry do not themselves establish who performs that retry. [Complete implementation and controls](https://github.com/eunomia-bpf/ebpfos/commit/5502d326c2f2ece4c2ae9c75ab5ae93094066b41).

The pointer-progress caps began a day earlier. On 2026-08-30 [dac529fd](https://github.com/eunomia-bpf/ebpfos/commit/dac529fde194c2a05e6caf87f44f63b8a47244a1) counted branches in the progress function, its caller and the distinct condition function, then set an i32 loop-carried budget to `I = min(256, 4096 / B)`. The constants were a declared cache-object maximum and jump-sequence budget; the pass did not derive a trip count from the actual chain. It decremented at the backedge and combined budget availability with the source Boolean condition and a volatile non-NULL pointer reload. Its fixture checked the formula, SSA names and emitted immediate. These are authored compiler checks, not evidence of source completion. [Producer and host fixture](https://github.com/eunomia-bpf/ebpfos/blob/dac529fde194c2a05e6caf87f44f63b8a47244a1/tests/target-upstream-jit-request/test_pointer_provenance.py).

Minutes later [d33194b8](https://github.com/eunomia-bpf/ebpfos/commit/d33194b8d5651af568da2afea66873b43ce92f5a) assigned the inner pointer chains `max(1, 4096 / (B * I))` iterations. It ORed counter exhaustion into the original NULL-stop condition, so exhaustion took the existing exit even with a non-NULL next pointer. The fixture expressly expected a chain budget of one for both matched records and checked the inserted stop/exhaustion instructions. Inference: matching an exact next-pointer relation does not establish that a one-node prefix completes the source traversal. Neither scoped compiler/consumer/test patch names a KVM comparison of an above-budget chain against completed native work. The [August 31 design note](https://github.com/eunomia-bpf/ebpfos/blob/1d8586bc2193eb5ea57c548fb29dd09376413053/docs/verifier-model.md) subsequently distinguished compiler visibility and analysis limits from source bounds, and explicitly left correct retry continuation unimplemented.

## Root cause

The [October 14 counted-writer diagnostic/CSV](../../experiments/v-verifier/COUNTED-BYTE-WRITER-STOP-20261014.md)
also exposes a stock-helper domain mismatch in the committed kernel source:
`DYNPTR_MAX_SIZE` is 16,777,215 bytes, while the global pointer/count contract
permits checked counts through 536,870,911. `bpf_dynptr_from_mem` returns
`-E2BIG` and clears its result above the former limit. Replacing an indexed
writer with this helper while ignoring its failure would lose source writes;
adding the smaller limit would restrict the source domain rather than prove
its original bound. This is source readback, with no dynptr lowering or
execution. Both source files and extracted facts are compressed under
`results/v-counted-byte-writer-20261014/helper-domain-*`.

The source lowering and wrapper had incompatible caps. Inference: boundedness was achieved by changing externally visible progress rather than implementing the original operation in resumable steps.

The October 1 recurrence came from duplicated producers: repairing the diagnostic source-provider wrapper left the package generator's wrapper unchanged. The October 2 failure was then an additional cap inside source lowering. All three layers needed review; matching a small request did not exercise them. [October 1 repair](https://github.com/eunomia-bpf/ebpfos/commit/a4f0b074), [October 2 control](../history/toolchain-before-end-state/retired-takeover/experiments/modules/char/large-read-summary.md).

The August implementation exposes an earlier form of the same mismatch: branch-count accounting limits compiler/verifier work, whereas an inode's last reference is a source obligation. Retaining the object prevents immediate loss of its bytes but does not perform the pending decrement, final release or eviction. This is the explicit contemporary diagnosis, not an inference that a fresh run leaked an inode. [Historical semantic-gap record](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/docs/verifier-model.md).

The September cap came from compiler branch counts, not a Linux limit on the work. Inference: the proof that an exit avoids the next effects was being asked to establish a stronger fact about completing or deferring those effects. The inspected recognizer identifies an integer zero result and stores; it does not establish the acquire operation's lock/resource contract or a later scheduler re-entry. `mustprogress` supplies no numeric attempt bound. [Actual recognizer and counter insertion](https://github.com/eunomia-bpf/ebpfos/commit/5502d326c2f2ece4c2ae9c75ab5ae93094066b41), [progress versus termination](timed-loop-truncation.md).

A cache-capacity label and aggregate branch count bound a compiler's chosen work allocation; they do not establish distinct-node visits, source completion or the verifier's explored-state cost. Inference: assigning a nested chain a share of an outer loop budget compounded that distinction. The August fixture proves what limit the producer intended to emit, without measuring the skipped source effects. [Actual formulas and assertions](https://github.com/eunomia-bpf/ebpfos/commit/d33194b8d5651af568da2afea66873b43ce92f5a).

## Options and trade-offs

Increasing a source quantum fixes a finite tested range but is not general termination proof. Silent short results violate P4. Native fallback preserves oversized requests but fails the all-eBPF architecture. Compiled continuations can preserve partial progress, error and fault ordering at greater compiler/runtime effort and some re-entry cost. Stock budgets remain unchanged.

Inlining the real state transitions can expose source progress to the stock verifier, at code-growth and compiler-analysis cost; it cannot prove another CPU will eventually make a retry succeed. Selecting a fixed attempt count is cheaper and bounds submitted work, but early return changes Linux cleanup. Retaining exact work and references in a compiled continuation costs state transport and re-entry, and requires a legal lock/IRQ/RCU boundary plus actual eventual completion. No timing comparison or general continuation implementation accompanies the August repair. Today's [P4/P7 and Execution](../design.md) owns that choice; the source-independent cap remains a retired diagnostic. [Then-current options and unimplemented obligations](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/docs/verifier-model.md).

Keeping the inserted counter in both admitted and executed BPF avoids a byte mismatch but still changes when the operation returns. A real source-permitted unsuccessful try may return at its original condition; using a compiler deadline requires a separate argument that this return is allowed and pending work will be performed. Faithful compiled steps can retain the source condition, state, resources and eventual effects, at added analysis and re-entry cost, only at a legal OS context boundary. Treating every integer zero-success call as an acquisition contract is cheaper but supplies no lock/IRQ/RCU proof. The patch measured no performance advantage for any option. Today's [P4/P7 and Execution](../design.md) require those contracts with unchanged stock admission. [Historical cap](https://github.com/eunomia-bpf/ebpfos/commit/5502d326c2f2ece4c2ae9c75ab5ae93094066b41), [live-resource transport](continuation-live-resource-transport.md).

The earlier outer/inner caps cheaply limit code submitted to stock analysis and keep the counters visible in LLVM, but a positive counter test cannot justify a new source exit. Recovering an actual container limit and its mutation/lifetime contract costs compiler analysis; a faithful compiled continuation costs retained cursor/resource state and re-entry while completing all pending effects. Inlining can expose real transitions at a code-size cost. None of these patches measures a runtime benefit, and branch-count division alone predicts neither verifier state exploration nor workload performance. Today's [P4/P7 and Execution](../design.md) requires source behavior and legal continuation boundaries; changing stock budgets is excluded by [AGENTS.md](../../AGENTS.md). [Contemporary alternatives and limits](https://github.com/eunomia-bpf/ebpfos/blob/1d8586bc2193eb5ea57c548fb29dd09376413053/docs/verifier-model.md).

## Decision and rule location

[Design Execution](../design.md) requires bounded steps re-entered until completion; P4 preserves source behavior. [AGENTS.md](../../AGENTS.md) prohibits raising verifier budgets.

## Notice it early

Test just below, at and above every generated quantum. Compare return length, transferred bytes and faults after partial progress.

Run the same above-cap request through the actual generated output as well as the standalone provider. Trace every source and wrapper progress limit; one repaired producer is not evidence that the product path consumed the repair. [Generated-wrapper repair](https://github.com/eunomia-bpf/ebpfos/commit/a4f0b074).

For reference-release loops, inspect the actual path to the final decrement and eviction as well as the counter. A proposed control with more source retries than the compiler limit must observe completion and reclaim, rather than only retained object memory or a successful return. This audit did not run that control. [Actual August host assertions](https://github.com/eunomia-bpf/ebpfos/commit/f7e2b86387ef59b61793e89705ec46061d617fcc).

For retries, hold the source condition true and let acquisition succeed for more than the compiler quantum. Check pending state, reference/lock ownership and actual later completion against separate native Linux; a source exit, a retained backedge and an executable flag alone cannot show completion. These are proposed discriminating controls, not experiments claimed by the historical fixture. [What that fixture actually checked](https://github.com/eunomia-bpf/ebpfos/commit/5502d326c2f2ece4c2ae9c75ab5ae93094066b41).

Inspect outer and inner budgets together. A proposed chain control should retain a non-NULL next pointer beyond the emitted inner cap, compare every source visit/effect and show who resumes pending work. Separately vary branch count without changing the source chain length to expose a compiler-derived limit. These are proposed controls for the inspected August rules, not passing KVM experiments. [Actual one-iteration fixture](https://github.com/eunomia-bpf/ebpfos/blob/d33194b8d5651af568da2afea66873b43ce92f5a/tests/target-upstream-jit-request/test_pointer_provenance.py).

## A geometric source bound preserves completion, 2026-10-11

[The halving rule and CSV](../../experiments/u-imports/halving-loops-20261011.md)
use a source recurrence and exit, rather than a compiler work allowance.
After the first logical shift, a w-bit count is at most 2^(w-1)-1, including
an initial zero that decrements and wraps. A continuing source edge requires
the shifted count to be positive; later optional decrements cannot wrap.
After w iterations it must be zero. The added scalar predicate is therefore
redundant, with every original exit and memory effect retained. No memory
bound, pointer fact or verifier budget follows from that termination proof.

The [exit-state proof follow-up](../../experiments/p-asm-files/affine-control-state-20261023/analysis.md) excludes output accumulators from a read-only source bound only when they cannot affect exit values, exit reachability or cursor recurrences. Trace the complete acyclic prefix reaching any exit; an exit condition alone misses control-dependent paths and PHI merges. Keep the existing source progress/effect proof first, and keep mutable cells, volatile reads and opaque calls outside this reduction. Ten paired dependency controls and native/eBPF comparisons cover those distinctions.

The [October 21 guard-visibility comparison](../../experiments/p-asm-files/loop-guard-canonicalization-20261021/analysis.md) found that later loop analysis missed the redundant guard's Boolean form and replaced a finite loop with nested iterators. Run LLVM simplification only when the geometric pass changed a function; broad late simplification can undo unrelated bit-count lowering. The source recurrence, effects and complete iteration range stay intact. The adjacent CSV separates baseline prototype changes from the compiler gain. The [loop effect follow-up](../../experiments/p-asm-files/loop-local-effects-20261021/analysis.md) recovers the existing source bound when surrounding effects remove `nosync`; synchronization, volatile reads and unknown calls inside the loop remain exclusions. The [header-exit follow-up](../../experiments/p-asm-files/header-loop-exits-20261021/analysis.md) preserves the original dominating exit and its PHI values before lowering child loops: an outer latch has already destroyed child iterators, so routing its exhaustion through their newly inserted cleanup destroys them twice, as KVM rejected. The [source-order follow-up](../../experiments/p-asm-files/source-loop-order-20261022/analysis.md) preserves containing-loop proofs before child calls hide their effects, defers to an existing tighter decreasing count, and ends private iterator lifetimes after destruction so sequential loops can reuse stack storage. Broad early counts regressed Adler-32 at the unchanged instruction limit; lifetime annotations also hid iterator induction in `ioperm_get`, so its opaque-storage scan now ignores those annotations while still rejecting ordinary reads and extra advances. Existing nested/sequential controls had stale enclosing-`nosync` expectations; the corrected expectations pass the unchanged baseline too.

The [logical-shift comparison](../../experiments/p-asm-files/shift-loop-progress-20261022/analysis.md) derives progress from the source shift and exit, excluding unrelated result accumulators. Recompute each shifted word from its initial value and the iterator ordinal; narrow words must remain zero past their width even in longer loops. This recovers the refreshed `inactive_is_low` instruction-limit refusal without changing a verifier budget.

An initial host expectation of 65 iterations for unguarded zero was wrong:
the original IR takes 64. The 80 retained native boundary comparisons include
that wrap and UINT64_MAX; the unnecessary initial-positivity restriction was
removed. Eight matcher controls withhold signed shifts, decrement-by-two,
the wrong continuation and unsupported width. These are host diagnostics.
Actual KVM admits three previously rejected own bodies, and 1,632 core
lookups match original canonical IR in a separate stock guest. The installed
Linux exception table and faults are not exercised. Raw:
`results/u-halving-search-20261011/`; whole-image WK admission remains pending.

[The core follow-up and CSV](../../experiments/u-imports/halving-core-followup-20261011.md)
adds `btf_record_find`'s independent KVM admission using the unchanged rule.
Signed midpoint searches require a different proof: canonical LLVM retains
wrapping `sub`/`add`, not `nsw`. The retained 32-step host arithmetic diagnostic
starts at `(0,INT_MAX)` and reaches a fixed midpoint of `-2147483647` while
the source continuation remains true. Do not infer geometric progress from
the word “binary search” or from signed division alone; require a proved
non-overflowing span. No rule relaxation or native execution follows from
this diagnostic. Raw: `results/u-halving-core-followup-20261011/`.

The [first-match pointer prototype/CSV](../../experiments/proto/archive/loops/strpbrk-verified-steps/analysis.md)
records a diagnostic timeout rather than a source cap. Both cut forms admit
in `results/proto-strpbrk-verified-steps-20261012-02/`, but one valid nested
no-match scan exceeds the controller's 100,000-entry limit. Its result
sentinel remains untouched; the incomplete comparison reports four errors.
The sixteen-call form completes. In `-03/`, raising only that controller
timeout lets the same emitted program sections finish after 261,631 pending
single steps, returning NULL and preserving the full native read sequence.
All 3,922 final comparisons pass. Source loops and verifier limits remain
unchanged. Test-driver exhaustion is an incomplete experiment, never a
completed source result or a reason to shorten the source traversal.

## Related lessons

[loop scalar range](loop-scalar-range.md), [native fallback](native-fallback.md), [copy in staging](copy-in-staging.md).

## A bounded timer-reader phase still had no Boolean answer

The [2026-10-11 hrtimer retry-step prototype](../../experiments/proto/archive/loops/hrtimer-retry-steps/analysis.md),
raw `results/proto-hrtimer-retry-steps-20261011/`, measured 120 final native
KVM cases with separate reader functions. An initial 120-case run passed
but GCC inlined its readers; the follow-up retained both functions with
`noinline` and reproduced every answer/event/phase count. Both runs remain
in the adjacent CSVs. A source-style reader and four-phase reader matched
all final answers and instrumented read-event arrays under identical staged private-object
changes. Linux's exported `hrtimer_active` agreed on every final stable state;
it did not observe the staged intermediate mutations. Across 1,932 pending
returns, sampled CPU identity and preempt count remained unchanged.

In 59 cases the first quantum was pending and eventual completion was true.
Mapping that pending result to false would report an active timer as inactive;
this is a comparison of measured outputs, not an installed capped kernel
implementation. The longest case used 264 one-phase calls with a selected
257-poll odd-sequence delay. The selected delay bounds this test schedule,
not Linux's writer-dependent retry count.

The reader must retain its original timer, selected base, sampled sequence
and phase. An odd-sequence wait keeps its old base even if the timer's current
base changes. Sequence/base validation can restart selection after inactive
reads; a true activity result returns before validation. The logical tuple
is 24 bytes on this guest, not a compiled transport measurement or a pointer
authority certificate.

These staged native objects stay live until the test finishes; no real timer
is enqueued, concurrent writer protocol or BPF admission is tested. Keeping
preemption disabled around direct step calls preserves the measured context
but proves no arbitrary scheduling boundary. Faithful C++ lowering still
needs typed references, ordering, context and a compiled re-entry runtime
under the unchanged verifier. The design's Execution/P4/P7 requirements
remain the rule; a quantum is a work partition, never a source return value.

### The saved timer LLVM body now supplies the compiled control

The [compiled timer-step prototype](../../experiments/proto/archive/loops/hrtimer-compiled-steps/analysis.md),
raw `results/proto-hrtimer-compiled-steps-20261011/`, closes the earlier
hand-written model's compiler gap for one saved body. C++ LLVM lowering
cuts both actual backedges and carries eleven conservative spills in a
120-byte record. Stock Linux 7.1.8 #10 rejects the original at instruction
14 after 78 processed instructions, then independently admits the step
and its four/sixteen-call groups at 173/188/236 processed instructions.
The step grows from the original's 74 instruction slots to 120, with zero
stack bytes rather than 24. These are admission and static costs; no BPF
entry executes or re-entry timing is measured.

Two native KVM runs of the saved source and actual transformed LLVM bodies
match all 120 final answers and exact address/value/width read traces. The
final run resumes from a distinct record allocation after each of 1,772
pending returns. Restarting at the source entry instead finishes with nine
wrong answers: the selected old base still runs the timer, but a fresh call
selects its new inactive base. Thirty-five cases are initially pending and
eventually true. The adjacent case, summary and admission CSVs preserve
these measurements and the earlier run; no general concurrent equivalence
proof is claimed.

Three permanently odd private-sequence controls remain pending after 64
groups, leaving the answer sentinel untouched. The source's infinite reader
is not executed for those controls. The finite observation supplies no
writer-progress bound. Actual typed reference lifetime, writer ordering,
CPU/IRQ/preempt retention and a legal kernel re-entry runtime remain open;
encoded pointer cells and admitted inherited untrusted-address read helpers
do not establish them. The [design's Execution/P4/P7](../design.md) still
owns these obligations. Pending must retain the source-selected state until
completion, rather than becoming a source Boolean or a fresh call.

The [implicit-result ABI control/CSV](../../experiments/v-verifier/IMPLICIT-INTEGER-RESULTS-20261011.md) retains two million-instruction-limit refusals: an unrestricted decrement loop and the same loop guarded to four reads still lose the relation in `count -= min(step, count)`. A separate iteration-bounded generic API admits and executes; it supplies no completion proof for the unrestricted Linux source. The ABI repair changes metadata, never Linux's count or verifier budget.


## A product rank still needed independent scalar scans, 2026-10-11

[The pair-progress control and CSV](../../experiments/u-imports/scalar-pair-progress-20261011.md),
raw `results/u-pair-progress-20261011/`, retain the complete source recurrence:
the positive pair product halves, giving fewer than 2w backedges. A pure
masked logical shift reaches an all-zero, permanent suffix after w shifts;
only its existing source `llvm.loop.mustprogress` excludes that suffix.
Without that contract, or with observable effects, the scan is left intact.
This proves an integer bound; it supplies no pointer/lifetime fact.

Counters alone still hit **1,000,001** processed instructions. Extracting the
proved scans as independently checked ordinary scalar helpers admits actual
canonical `gcd` and every helper in **20,278**; **4,466** separate-native KVM
pairs retain both mutable source branches and all input words. The final
rebuilt source and execution objects match their measured bytes. One
incorrect authority-table path refuses before verification and is corrected;
that failure is retained. Full-image WK acceptance remains pending.

The [sparse bitmap regression repair](../../experiments/u-imports/bitmap-scan-regression-20261011.md)
recovers `llc_count_cores` after a shorter least-set-bit expansion loses the
verifier's cursor relation. Its bound follows from the source's filtered
nonzero word and strictly advancing cursor, rather than an imposed work cap.
A merged zero-exit cursor initially defeats that proof; checking its source
paths repairs the rule. The remaining latch-select shape stays unsupported.
Paired loads recover the original and both real helpers; 2,048 separate-native
records retain ordered bit contributions and source exits. WK acceptance is
pending; the original core-count body is load-only.

## A hash count did not bound its bucket walk, 2026-10-11

The [ftrace lookup cut](../../experiments/proto/archive/loops/ftrace-lookup-verified-steps/analysis.md)
retains the actual `ftrace_lookup_ip` body: `count` and the modified flag
decide emptiness, then traversal follows volatile next pointers until a match
or NULL. Four private count-one cases still need 17-/2,048-entry miss/tail
walks. Both returning forms preserve their complete source answers and read
traces; all 736 separate-native/JIT comparisons match with a 96-byte record.
Primitive/group verify independently under unchanged stock limits. A
count-sized cap would miss the tail matches and truncate read traces; no capped
variant is executed and these inconsistent private counts prove no live Linux producer
protocol. Raw `results/proto-ftrace-lookup-verified-steps-20261011-01/` and
adjacent CSVs retain that scope. A summary count cannot supply a loop bound
without its actual source invariant; typed RCU lifetime and legal compiled
re-entry remain open.

[Sparse scans beginning above zero/CSV](../../experiments/u-imports/bitmap-start-20261012.md)
find the opposite mistake: requiring a zero initial cursor withheld a real
source termination proof. The xstate source starts at2; exposing62 visits
admits its previously rejected body in a same-image pair. The source family
matches2048 separate-native ordered traces and packet guards. The verbose
load still fails ENOSPC despite a named success; an identical-object quiet
replay returns0. A full diagnostic buffer is not a successful load, and a
proved scalar loop bound supplies no array or pointer fact.

[Carried bitmap progress/CSV](../../experiments/u-imports/bitmap-word-20261012.md)
supplies a different source rank: each visit clears one selected set bit of
the exact carried word. Both initial and backedge index/word pairs must match;
word width alone cannot justify progress with an unrelated or stale index.
The complete scalar/vector scan arithmetic is checked, then the source's
32-visit bound admits the timer core at81,269 processed instructions on the
same image.22 source controls and21 cursor compatibility cases pass;
2048 ordered scalar results and five packet guards match separate native
Linux. Literal undefined/poisoned initial words refuse. Every source exit
and effect remains; no array, pointer, publication or retry-termination
permission follows. One focused original gain, next WK acceptance pending.

The [returning-call compiler/CSV](../../experiments/u-imports/returning-calls-20261012.md)
implements the earlier child-error counterexample in the product cut: source
returns and compiler statuses have distinct treatment. Its128 actual failed
resumes preserve the pending caller phase and source result; restoring the
child phase completes with native output. The first failure may change a
private status temporary, so demanding byte equality with the pre-error
record was an overstrong host assertion. Later failed resumes preserve the
whole record. Source effects and child storage remain unchanged throughout.
Raw `results/u-returning-calls-20261012/` also retains the missing real-callee
open failures and the later actual pointer-store rejection before repair.

The [source NULL-check repair/CSV](../../experiments/u-imports/resume-null-checks-20261013.md)
records another resumption trap: direct header dispatch bypasses a dominating
preheader check. Restore only the input body's exact immutable-argument fact
on active phases; preserve original NULL exits and completed idempotence.
All 2,049 separate-native results match and 128 invalid active NULL resumes
preserve the private image. An unchecked loop remains byte-identical and
rejected. Real `count_strings_kernel` still rejects when a saved task pointer
reloads as scalar; `bpf_prog_array_length` cannot open without its referenced
data binding. Source nullability is not typed-record storage or closure.

The [private scalar-progress control/CSV](../../experiments/u-imports/private-loop-progress-20261013.md)
finds the opposite source-audit mistake: an exclusively private stack word
and an empty tied operand binding make no observable iteration progress.
The existing source loop promise therefore excludes the division helper's
infinite zero path. Shared, volatile, atomic, escaped and opaque cases remain
excluded. `iter_div_u64_rem` moves from the instruction15 loop rejection to
named original admission on the same image; all 2,050 separate-native results
match, including two actual quotient wraps beyond four billion iterations.
The repaired clock object stays byte-identical. No new source exit or cap,
annotation, native provider, kernel change or verifier budget follows.

The [relative cursor compiler/CSV](../../experiments/u-imports/relative-cursors-20261013.md)
removes absolute pointer storage when exact constant-stride source progress
can be represented by an offset from the original base. It changes no source
completion or bound. All 4,096 before/after comparisons match separate native
Linux; the string records shrink16 bytes, while the allocator child grows8.
An initial broad cast reconstruction also changed unrelated cursor-free
code; the final rule restricts it to accepted cursor bases. A mutable-field
control preserves its single capture, and duplicated switch edges keep equal
PHI incoming values. Offset storage supplies no bounds, lifetime or field
nullability permission; private layouts and call epochs remain obligations.

The [private integer-state repair/CSV](../../experiments/v-verifier/PRIVATE-INTEGER-STATE-20261013.md)
finds that an exact-power-of-two selection loses a bitmap index one value short
of that interval, and a saved tail offset loses its range independently. Encode
source-proved numeric values in a containing bit interval and preserve the
codec across both ordinary spills and nested-header copies. Legal values
reconstruct exactly; unused codes gain no source or allocation fact, and the
verifier checks their complete interval. Typed pointer origins and external memory
remain unchanged. Numeric encoding alone still reaches the unchanged instruction
limit. Close loaded read-address origins and uses before storing their full-width
bits, preserving the existing checked readers; four complete scoped loads then
admit. The existing reader family matches2,048 separate-native results and the
bounded-loop family matches560 complete records, including NULL exits, timeout
boundaries and chunk remainders. Inspect actual saved field types before another
guest: a closed read graph alone still leaves pointer spills contextual. Raw
`results/v-private-integer-state-20261013/` retains every earlier failure.
The merged U/V build preserves the four measured ELFs and reader ELF exactly.
## Allocator ordinary effects, 2026-10-13

The [numeric-iterator source rule/CSV](../../experiments/u-imports/numeric-effect-loops-20261013.md)
uses the original progress contract and complete fixed-cell state, rather than
a guessed short search range. The allocator caller's independent global check
passes with its real helpers retained; the full load then reaches the real
scan's nullable-pointer refusal. Its877,432 processed instructions remain near
the unchanged limit. Two iterator variants match4,096 separate-native records;
the smaller test radix exercises carries without changing the production bound.
This loop result grants no metadata validity or non-null field-read contract.

## Stock may_goto has a real valid-input timeout, 2026-10-15

The operator-requested [may_goto prototype](../../experiments/proto/archive/loops/may-goto-live-loops/analysis.md) tests an explicit error policy rather than claiming an equivalent product lowering. Three actual Linux loops match10,568 BusyBox-workload returns with zero exhaustion. Separate valid8-MiB inputs make all three transformed bodies return-ETIMEDOUT at65,536 back edges, while original Linux finishes with8,388,608/0/8,388,608. Stock x86 refreshes its counter subject to a time interval, so the instruction is not a fixed source trip bound. These read-only bodies avoid source-write rollback, but a caller still needs an error channel. Raw `results/proto-may-goto-live-20261015-08/` and adjacent workload/stress CSVs retain both observations; no verifier limit changed and no universal completion claim follows.

The October15 [checked-loop iterator regression/CSV](../../experiments/u-imports/loop-iterator-exits-20261015/analysis.md) shows that an explicit failure exit still has resource obligations: the new timed escape in `__pick_last_entity` bypassed three numeric-iterator destroys and stock verification rejected the terminal effect. Exact local may/must liveness now supplies cleanup only when every incoming path agrees; escaped or conditional state refuses instrumentation. The single lost scheduler admission recovers with four retained controls in ten KVM loads. This proves admission of the cleanup, not scheduler execution, workload non-exhaustion or per-call cost.

The October17 [compiler RCU cleanup/CSVs](../../experiments/u-imports/rcu-terminal-scopes-20261017/analysis.md) repeats this resource issue for checks inserted after atomic scopes: NULL failures and loop exhaustion must close the compiler-added RCU interval on every feasible error edge. Emit failure cleanup after its predecessors exist, and require one agreed scope identity; source/nested/ambiguous scopes retain their refusal. All12 saved stops advance,6 admit in this recipe,0 new names link. This preserves added-scope balance only: native lock cleanup, accepted effects, valid-input budget exhaustion and complete retry semantics remain open.


The [October18 retained-scope replay/CSVs](../../experiments/p-asm-files/retained-rcu-20261018/analysis.md) extends the same cleanup to already-lowered units whose old function marker lacks per-call identities. Recover an identity only from matching native acquire/release witnesses,adjacent stock calls,the same lock object and a complete agreeing CFG;the function marker alone grants nothing. All20 saved P stops give17 advances/6 recipe admissions,0 new linked names;3 graphs still refuse. Preserve the declaration’s checked native-call witness on a new stock unlock:without it,the dependency reader reports outside BPF support in17 units even though the call ABI is unchanged. All4105 saved admissions yield one changed body,which retains fresh paired KVM admission.42 actual verifier receipts and20480 KVM userspace mock-primitive state pairs retain the execution scope. Native lock cleanup and full mixed-context acceptance remain open.


## RT source-list recurrence (2026-10-18)

The [file/pipe arrivals](../../experiments/rt-live/file-arrivals-analysis.md)
retain the initial failures and their correction. A vmsplice workload assumed a full257-byte return into a one-page pipe. A later controlled page-crossing run observes128 bytes, drains that completed prefix, then submits129 remaining bytes in both native and compiled KVM. One earlier compiled failure lacked exported checks and remains unattributed; the short-I/O correction is not presented as a proven diagnosis of that failure. The common batch launcher now drains/restores the controller before exporting a failed workload, with a deliberate exit7 KVM control.


## RT paired user-write recurrence (2026-10-18)

The [shared group-list PoC](../../experiments/rt-live/distinct-components-20261018-01-analysis.md)
initially checked only an even256-ID fault prefix. A later odd255-ID protected-page
boundary revealed that a packed64-bit store faults before Linux's scalar32-bit
writes would, losing a valid prefix element. Actual KVM catches the byte
mismatch; pair failure now retries the original two scalar writes in order,
and both final native/compiled pairs pass both prefix parities. Equal successful
outputs or equal return errno do not establish equal partial user-memory effects.
This remains a bounded exclusive-output check, not all concurrent user faults.

## Rounded private-state ranges, October19

The [exact-state regression and CSV](../../experiments/v-verifier/ENTRY-EXACT-STATE-20261019/analysis.md)
shows why a containing bit interval can still lose admission: the source index
is0–19,but a five-bit reload also permits20–31. The unchanged verifier rejects
the20-element table at offset124. Both the frozen compiler and a current-source
control reproduce it on the same cached input. Decode unused physical codes
with an unsigned minimum to the source-proved maximum before adding the base;
all legal values still round-trip,and the20-traversal source bound and early exits remain. One real
integer normalization replaces the lost bound;it grants no allocation or pointer
fact. Complete admission recovers with the same writer authority and NULL sites,
while the complete load grows127→147 BPF slots. A4096-case nonzero-base host
control matches result and effects. The normal perf ABI attempt returns equal
errors in separate native/compiled guests but records zero replacement calls:
the individual body differential and cycle cost remain unmeasured. The function
was already in the linked-name union,so this regression repair adds no headline
name.

The October19 [whole map-bound regression refresh/CSVs](../../experiments/v-verifier/ENTRY-LOOP-BOUNDS-20261019/analysis.md) adds tty_termios_encode_baud_rate to the AMD loss. Its frozen callback accesses offset248 in a248-byte map. Both current pipelines already admit both exact cached inputs;do not attribute that recovery to the interval codec alone. The rebuilt codec retains two umin(index,30) tty reloads and the existing umin(index,19) AMD reload. Shared switching retains both old links and observes64 compiled tty calls with160 native-matching speed readbacks;no new name or loop-completion cap is introduced.

The October20 [RT BTF batch/CSV](../../experiments/rt-live/array-query-batches-20261020/analysis.md) finds three numeric iterator references live at a generated NULL failure because LLVM lifetime markers were classified as escaping stack storage. Treat those non-access markers like debug uses; retain exact may/must liveness, real escape refusals and ordinary verifier checks. The original lifetime control refuses, all14 repaired controls pass, and the same named-type query then verifies and publishes. Its native callers are inlined, so admission and publication supply no body-execution claim.

The October24 [shift-threshold controls/CSV](../../experiments/p-asm-files/shift-bound-intake-20261024/analysis.md) distinguish testing the incoming value from testing its shifted successor. A rotated test of the incoming value can execute one final zero-valued trip; its effects must survive the compiler's redundant counter guard. The generic unsigned proof retains that trip, passes 852,454 host result comparisons and 393,216 native/BPF KVM fixture comparisons, and supplies no original-body admission or timing claim.

The [RT scheduler loop-fault trial/CSV](../../experiments/rt-linking/scheduler-loop-fault-20261024/analysis.md) separates a deliberately nonterminating source edit from its checked version: stock first rejects the loop, then one existing timed backedge reaches ELOOP and revokes only the calling task. It does not prove the source loop terminates. Task failure exits require an integer-returning entry with no source memory or call effects, so an early return cannot abandon source locks/references or partial writes; fifteen controls retain ordinary exceptions, source bounds and unchanged providers. A stable selected peer keeps its exact view while the faulting task resumes400 native yields without a restore request. All fault-view and loader descriptors close before execution; the program ID later disappears while the task is still alive. This is task-local binding recovery, not a proof of stateful rollback or physical JIT-page reclamation.

The [RT file-loop fault/CSV](../../experiments/rt-linking/file-loop-fault-20261024/analysis.md) keeps callback error return separate from task revocation. A checked effect-free write_null returns ELOOP through VFS; the supervisor revokes its object view only after the failed application drains. The same file held by a global worker then recovers. An application that handles the error without failing does not trigger this supervision policy. Stock timed backedges use initialized slots in the current BPF function frame, so the native-context check may recognize that exact resolved operation without admitting other helpers. Direct source rejection, stock global admission, old binding refusal and new execution remain separate evidence;32 scope controls preserve normal exceptions/providers/bounds and refuse source effects. This establishes neither source-loop completion nor stateful or in-call object rollback.

The [RT in-call file recovery/CSV](../../experiments/rt-linking/file-direct-fault-20261024/analysis.md) closes the handled-error gap for effect-free callbacks: the compiler passes the real live file to a non-sleeping revoke operation before returning ELOOP. Per-view locking serializes table publication/removal with revocation; code leases survive until final file release. The admission caller gets its file from the stock task-file iterator, never a synthetic allocation. Authorize the destructive operation at load with CAP_SYS_BOOT. At native binding, match the resolved core-relative call address on x86; far-call JITs retain the BTF ID, and the temporary kfunc table is already gone. Ten classifier controls retain rejection of other calls. This does not justify abandoning source locks, references or partial writes.
