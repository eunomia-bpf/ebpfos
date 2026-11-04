# Re-entering a loop could reload a value the source captured once

A resumable loop must retain source values computed before the loop, including values used after completion. Recomputing a mutable load or effectful call on each entry changes behavior even when the loop's PHIs are restored correctly.

## What happened

[5d4bf5c6](https://github.com/eunomia-bpf/ebpfos/commit/5d4bf5c6), 2026-10-05, and the [complete snapshot record](../history/toolchain-before-end-state/p-loop-native-entries/SNAPSHOTS.md) save integer invariants that cannot be recomputed from current arguments. Its differential deliberately changes the invariant's source memory inside the loop; 1,000 new snapshot cases and 5,000 prior cases pass. In four-vCPU KVM, a 24-byte frame retains the original entry counter over 600 parent entries for 280 logical calls and 1,200 child entries for 600 calls. Parent/child admit at 813/723 processed instructions; the original control exceeds one million. Pointer and oversized snapshots remain unsupported. The frozen full-cohort recipe stays 13 compiled out of 1,031, with admission and running unmeasured. Raw: `results/p-loop-snapshots-20261005/`.

## Root cause

The [October 14 trace-type parser](../../experiments/proto/archive/loops/filter-type-verified-steps/analysis.md) exposes the same capture obligation in a report model: canonical `strchr` reads the next byte in its latch, compares it with the target, then carries the nonmatching byte and cursor into the header. The first report places its edge marker before that read and fails after both KVM guests pass. Correcting the report to the actual edge order audits the same complete outputs. The compiler cut was already correct: words 194/195 preserve the already-read byte/cursor, and resumption tests the saved byte for NUL without rereading it. Failed/repaired scripts and assertions remain under `results/proto-filter-type-20261014-03/`; no executable or guest changes. A source read before a cut remains a captured value even when its corresponding test occurs after resumption.

Inference from the control: a value invariant in the source loop is not necessarily repeatable at a new physical entry. Its load or call has a source-time meaning, and completion code can still depend on it.

## Options and trade-offs

Recompute pure argument-derived values to save frame space. Save mutable-load and call results to preserve source behavior, paying storage and dispatch cost and introducing typed lifetime obligations for pointers. Rerunning effectful preludes or dropping values to fit a frame violates fidelity. The historical 64-byte/64-iteration subset is a control limitation, not a stock limit or proof for arbitrary kernel scopes. [Design Execution, P4/P7 and Performance](../../docs/design.md) requires faithful same-CPU compiled re-entry and measured cost.

## Decision and rule location

The scalar subset was extended; its native entry machinery was later [retired](../../docs/design.md). Pointer state, locks, IRQ/RCU scopes and restart effects remain open in the compiled runtime. Rules live in Design Execution and Safety, not in the old fixture's quantum.

## Notice it early

Change pre-loop source memory during the loop and inspect both iteration and completion values. Count logical calls separately from physical entries and test that prelude effects execute once.

## Related lessons

[Bounded I/O continuation](loop-caps-short-io.md), [checkpoint exit PHIs](checkpoint-exit-phi.md), [entry restart partial effects](px1-entry-restart-partial-effects.md).

## Bitmap argument-record capture, 2026-10-11

The [bitmap LLVM-cut prototype](../../experiments/proto/bitmap-loop-step/analysis.md)
keeps a word index and count in an eight-byte scalar cursor, but re-enters its
saved scalar-tail prelude. That prelude reads the encoded bitmap address from
an argument cell. A fixed bit count permits recomputing the word limit; the
memory-loaded address needs its original value or an immutable argument record.

Twelve native stock-KVM controls change that cell after the first pending
return, keeping both old/new bitmaps allocated and unchanged. Re-reading the
new cell changes every answer; freezing the original encoded value preserves
all twelve original-source results. This staged control isolates argument
capture, not live bitmap mutation. The main fixed-record comparisons complete
24,591 source/step/oracle pairs at quanta 1/4/16 with zero differences.
Raw: `results/proto-bitmap-loop-step-20261011/`; adjacent argument-record,
case and summary CSVs retain outputs and scope.

These are native executions of compiled original/cut LLVM bodies, not a
compiled re-entry runtime or pointer-authority proof. Eight scalar bytes exclude
captured arguments, their storage and lifetime. Retaining cursor PHIs alone
cannot justify reloading a value the source captured once. This updates the
existing capture obligation; no scalar-pointer storage rule is introduced.

## Nested string scans retain the first reject byte, 2026-10-11

The [actual LLVM strcspn cut](../../experiments/proto/archive/loops/strcspn-compiled-steps/analysis.md)
now carries both nested scan states and pre-loop captures in a 184-byte scalar
record. Separate native original/cut objects in KVM agree on all 6,348 fixed
string comparisons and every read's address/byte sequence. Six further cases
change the argument cells or first reject byte after the first pending group.
For the original, a native observation hook stages the same reject-byte write
after the corresponding third/sixth/eighteenth source read. Source and cut
return 257 with matching reads; fresh-entry restart rereads the changed first
byte and incorrectly returns zero in all three controls. Both old/new strings
remain allocated. These controlled interleavings are not a general kernel
string concurrency or pointer-lifetime proof.

The final harness also resumes from a different allocation after each of
279,483 pending returns. Earlier versions copied through heap storage but
executed at the old record address; their results did not establish relocation.
The repaired run checks the changed address explicitly and has zero relocation
errors. It retains all source addresses at full width and introduces no typed
kernel pointer authority. Native instrumentation drops source purity/capture
promises because its observer logs addresses and stages writes; that diagnostic
hook never enters BPF. All final BPF objects remain byte-identical to their
previous stock load controls. Raw
`results/proto-strcspn-compiled-steps-20261011/attempt-5/` and adjacent case,
mutation, summary and byte-comparison CSVs retain the final scope. Pre-loop
read results and captured address cells have source-time meaning even when
only the inner loop is resumed.

## Retry reloads and per-attempt head capture, 2026-10-11

The [printk sequence retry cut](../../experiments/proto/archive/loops/printk-sequence-verified-steps/analysis.md)
tests both source-time meanings in one real closure. Sixty controlled native
histories advance the finalized sequence by four on every retry; descriptor
validation also advances the live head by 17 after its earlier load. The cut
resumes the retry header, reloads the sequence and uses the head captured in
that attempt's SSA values. Both one-/sixteen-call entries match all 160 native
observations, including 100 uninstrumented original controls, and preserve
every source read. Freezing the sequence across retries or rereading the head
after validation would compute different answers for these histories; those
incorrect variants were not separately executed. Raw `results/proto-printk-sequence-verified-steps-20261011-06/`
and adjacent CSVs retain the measured scope. These staged private fixtures
establish no arbitrary SMP publication or lifetime contract.

The [October26 V cold-manager snapshot repair/CSVs](../../experiments/v-linking/f1-init-lifetime-20261026/analysis.md) exposes the same distinction across an ordinary helper call: after a new lifecycle probe, the manager reloads the map's count and the stock verifier cannot reuse the earlier bound for the journal's memory/length arguments. Capture count once, check that scalar, and use the same snapshot for preparation and append. The original rejection remains under run02; the final unchanged-budget manager loads and switches 44,082 entries in KVM. This is cold control code, with no added work in a replaced function.
