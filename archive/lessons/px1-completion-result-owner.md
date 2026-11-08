# Redirected completion can wake a consumer reading stale result state

Delivering a completion to a replacement request does not redirect result
stores through an admitted producer's saved old pointer. Synchronization and
result ownership are separate parts of that operation's behavior.

## What happened

On 2026-10-10, [af87cb3f](https://github.com/eunomia-bpf/ebpfos/commit/af87cb3ff66d2b3e357c64a40a751d1ba344453d)
published the [native request prototype](../../experiments/proto/archive/runtime/completion-result-owner/README.md), which
gates a producer that captured the original request before publication. The
request carries a native completion, result, sequence and status. After copying
semantic state, one method leaves producer stores on the original but reloads
only the signal target. A consumer parks on the selected request and reads its
fields immediately after the actual completion wait returns.

KVM `results/px1-completion-result-owner-20261010a/` delivered all 48 notifications.
All 16 completion-only redirects nonetheless read the initial copied result,
sequence 23 and `-EINPROGRESS` status. The original held the produced result,
sequence 24 and success or `-EIO` status in the same post-wait observation.
All three selected fields were stale in every such case. Unchanged objects
and whole-request reloads returned all 32 expected field sets. Persistent
`complete_all` state and ordinary token consumption behaved correctly in all
cases, including stale-data cases; both queues were empty after every join.
[Analysis and adjacent CSV](../../experiments/proto/archive/runtime/completion-result-owner/analysis.md)
retain 50 records, 15,582 bytes. Locked copy/publication measured 80–500 ns;
this is not an ordinary-call benchmark or general switching bound.

## Root cause

The [previous saved-producer lesson](px1-completion-old-producer.md) showed a
notification stranded on the old completion. Redirecting that notification
removes its delivery failure here, but the producer still writes a different
request object from the one the consumer reads. Write completion precedes
signal entry in every recorded case. The consumer observes those produced
values in the original, so this run does not identify insufficient memory
ordering as the cause of stale selected fields.

[Native completion source](../../kernel/kernel/sched/completion.c) operates
on its passed completion, not the surrounding request's result fields.
[Design](../../docs/design.md) owns faithful replacement and state migration. The
fixture's whole-request reload chooses one object for stores and signaling
and preserves the tested result. It changes native addressing explicitly;
publication does not automatically rewrite the producer's saved stack pointer.

The requests share one native layout and remain resident. No subsequent
publication intervenes between whole-request selection and signal. Arbitrary
old frames, concurrent switching, payload conversion, externally visible side
effects, consumer retries, rollback, reclamation, BTF migration and compiled
eBPF remain untested. The experiment adds no forwarding or coexistence path
to the product.

## Options and trade-offs

Redirecting only completion is cheap and delivers the event here, but separates
the signal from its produced fields. Selecting one request for stores and signal
preserves these outcomes while changing explicit native addressing and requiring
the selected object to remain stable. Quiescing the entire operation before
migration avoids split ownership at a potential waiting cost. Forwarding or
copying after production would need ordering, failure and side-effect arguments;
neither is measured. Keeping the original object alive alone prevents expired
access but cannot make replacement fields current. These choices must satisfy
P4/P5 in [design](../../docs/design.md), and instrumented timings do not choose among
them for performance.

## Decision and rule location

[Design Safety](../../docs/design.md) owns whole-call versions and abstract-state
preservation. This diagnostic records result ownership separately from wait
delivery; it adds no forwarding, consumer retry or compiled migration policy.
The stronger runtime protocol remains unimplemented and untested here.

## Notice it early

Check notification delivery and payload values separately. Record which object
receives each store and which queue receives the signal, then read both objects
after the consumer's wait. Include success and error statuses: a completed wait
can still leave the selected request reporting that work is in progress.

## Related lessons

[Saved producer targets](px1-completion-old-producer.md),
[counted completion state](px1-completion-state-transfer.md),
[stores versus final values](store-event-versus-final-value.md).

RT’s October 17 [constructor-result delivery](../archive/experiments/pp-process-versions/delivery-analysis.md) repeats the distinction between invocation completion and result ownership. Restoring cancellation after a successful constructor can terminate its thread before ordinary return-value handoff; the file stays open while the surviving result still says EINPROGRESS. Four KVM boots compare the exact return-only header with a generic cold delivered-result API:32 control files require explicit manual transfer/reap,whereas64 final cancellation cases publish32 successful descriptors and32 failure errors before cancellation is restored. The constructor still owns partial cleanup,and result storage/code/object leases must outlive the thread. Deferred/asynchronous cancellation and child method calls pass;owner representation and ordinary calls stay unchanged. This is native bootstrap result ownership,not arbitrary callback discovery or compiled-runtime/process-death recovery.

RT’s next [cold update delivery step](../archive/experiments/pp-process-versions/update-delivery-analysis.md) finds the same ownership gap after a successful apply returns a descriptor. Four native/compiled KVM boots leave32 control objects unclaimed until explicit diagnostic reap;the delivered update API publishes32 descriptors and128 error outcomes under the existing owner before cancellation resumes. The pending-recovery lock helper itself reenables cancellation while returning EOWNERDEAD,so delivery after that helper is too late:the new path checks the gate while holding the owner and publishes before unlock. Real pending inverses and caller-owned borrowed arguments retain their old ledgers/cursors. Legacy return-only APIs keep their caller handoff obligation;owner/layout and ordinary component calls remain unchanged.

Recovery has the same completion boundary:the inverse may finish and clear its argument while selector restoration still refuses,or the complete journal may retire before a cancelled thread observes success. The [delivered-recovery API and KVM cases](../archive/experiments/pp-process-versions/recovery-delivery-analysis.md) publish each attempt under the existing cold owner. Across320 cancelled recoveries,160 delivered outcomes preserve96 errors/64 successes;160 return-only controls leave storage unchanged. EINVAL/ERANGE keep the inverse;EBADF after inverse success keeps only the selector backup;success and idle no-op publish0/0. Borrowed leases follow unfinished ledger entries,not only the original update result;no context is automatically freed. Native bootstrap storage/alias contracts and general worker/IRQ compatibility remain explicit.

The [effect/result handoff step](../archive/experiments/pp-process-versions/effect-commit-analysis.md) exposes the same gap inside an interruptible apply:BC has reached the pipe while its result remains EINPROGRESS. Across separate native/compiled KVM boots,32 deliberately unsafe absent-result retries duplicate BC;32 protected operation/result intervals preserve exactly AuvBC. A cold signed-word receipt is stored before cancellation resumes,and the source inverse projects it through EINVAL/ERANGE/EBADF recovery. Diagnostic write counts never authorize recovery. A missing receipt cannot establish that an effect did not happen;protected callbacks must return normally and may delay cancellation while blocked. This is caller-owned native bootstrap storage,not durable exactly-once I/O or inferred rollback.

The [effect-prefix follow-up](../archive/experiments/pp-process-versions/effect-prefix-analysis.md) separates individual result ownership from publication of a completed sequence. Two native/compiled KVM boots retain both B/C write results in32 deliberately split controls,yet cancellation leaves completed=1;an unsafe prefix-only retry duplicates C.32 protected appends publish the result and completed count together before cancellation and preserve AuvBC through joint inverse/migration/selector recovery. Failed operation attempts also advance the prefix;full/invalid ledger refusals invoke no operation. The runtime never sums or retries effects:source semantics and surviving caller-owned slots,serialization and leases remain required. Reset/reuse waits for readers and recovery,not merely operation return.


RT's [task-local trial rollback](../../experiments/rt-live/policy-conflict/rollback-analysis.md) repeats the missing-receipt distinction at a control request. An ordinary BPF_F_WRONLY request map accepts an update and the verified manager selects the eager mmap root,but reading its reply returns EPERM. The deliberately late-journal control reports idle while a real SQLite call executes eager code. The cold owner now arms and pins both graphs before dispatch;failed begin/restoration retains a pending journal and blocks commit until explicit recovery through a usable manager. Three KVM boots pass326 checks,24 probe-free lifetime checks and12 required peer-overlap observations;the root stays alive through its backup and retires on commit while the other task keeps scanning. A transport error cannot establish that selection did not happen. This is native bootstrap selection ownership,not durable exactly-once effects,arbitrary cancellation or a full state inverse.

RT's [close-recovery follow-up](../../experiments/rt-live/policy-conflict/close-analysis.md) finds the same lost-reply gap in owner destruction. The preceding actual header fails12 subject checks in KVM:close selects native but reports initialized/idle,so retry closes the owner and rollback returns EINVAL. Close now uses the existing trial-to-native journal before dispatch,retains its previous lease after EPERM,and refuses commit/retry until explicit recovery. A frozen recovery channel also refuses without clearing the journal;healthy recovery restores eager execution while the scan peer progresses. Three final boots pass384 checks,24 probe-free graph checks and14 required overlaps. All80 common native observations match;compiled bodies and ordinary-call instructions are unchanged. Graph existence alone would not prove the close backup because the eager peer also retains it;the actual owned descriptor is checked separately.
