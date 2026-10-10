# Empty completion queues can retain counted or persistent events

A completion's Boolean readiness does not describe the future wait history.
An empty wait queue can accompany multiple stored `complete` tokens or the
persistent `complete_all` state. Reconstructing `done` as one Boolean loses
that distinction even when the first readiness check agrees.

## Measured evidence

The [native prototype](../../experiments/proto/completion-state-transfer/README.md)
creates zero, one or three tokens or calls `complete_all`, optionally consumes
one token, selects unchanged/exact/Boolean/cleared state and executes four
native timed waits. Its first KVM run,
`results/px1-completion-state-transfer-20261010a/`, completed all 128 cases and
512 waits. [Analysis and adjacent CSV](../../experiments/proto/completion-state-transfer/analysis.md)
retain 514 records, 102,372 bytes, including separately executed unchanged
controls and derived totals.

Exact-copy and unchanged controls each had 56 successful waits. Boolean state
initially matched `completion_done` in all 32 cases, but lost 36 successful
later waits across 16 cases: 12 from three-token counts and 24 from persistent
completion. Cleared state lost 56 successful waits across 20 cases. Both queues
were empty after every case. In all 16 unchanged/exact `complete_all` cases,
four waits left `done=UINT_MAX`; each Boolean version allowed one success.
There were no extra successes or native cleanup errors. Locked selections
measured 70–240 ns excluding initialization and waits; this supplies no ordinary
call benchmark or general migration bound.

## Cause and replacement boundary

[Native completion source](../../kernel/kernel/sched/completion.c) decrements
ordinary positive counts on success but never decrements `UINT_MAX`.
`complete_all` establishes that persistent value; `reinit_completion` ends
it under its lifecycle contract. The earlier
[token-consumption lesson](px1-completion-token-second-wait.md) covered repeated
consumption of one event. Here equal Boolean readiness hid different sequences
of later waits during a replacement control.

[Design](../design.md) owns faithful state migration. Preserving a scalar's
width or an empty list alone does not explain its OS meaning. This prototype
copied only `done` into an independently initialized object, preserving the
new lock and queue rather than copying their bytes. With exclusive future
use, exact state retained the observed behavior. Boolean reconstruction and
fresh initialization changed it.

No concurrent publisher, sleeping waiter, saved old producer or rollback is
measured. The original remains resident with its previous count in replacement
cases. Exact copying therefore does not establish event uniqueness or handle
redirection if old users can still signal or consume it. BTF-generated migration,
code retirement and compiled eBPF remain untested; no product policy was added.

## Discriminating control

Compare more than the first readiness result. Include zero, multiple events,
already-consumed state and `complete_all`, then record several actual waits
and the count after each. Keep the old producer boundary explicit before
calling state copying a complete replacement protocol.

## Later saved-producer control

The [saved-producer record](../history/data/px1-completion-old-producer-20261010a.md) now measures a separate boundary that the original exclusive-use fixture left untested. Exact count copying retains the initial token but a producer holding the old completion pointer sends its later event to old storage. The replacement waiter expires. Unchanged and explicitly retargeted native controls deliver that event. Its linked CSV retains the actual captured target, active target, queue membership and both objects' final counts.

The original fixture's state-copy result remains valid under its exclusive-use assumptions. This later control shows why a complete replacement protocol also needs producer-reference ownership: field copying does not redirect future operations. Both objects/code stay resident, and the retargeting is explicitly synchronized; no arbitrary handle migration or reclamation proof follows.
