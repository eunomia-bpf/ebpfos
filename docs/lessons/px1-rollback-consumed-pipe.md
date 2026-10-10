# Local rollback cannot retract output already consumed by another process

## What happened

On 2026-10-10 the [native KVM prototype](../../experiments/proto/rollback-consumed-pipe/README.md)
ran 72 pipe cases. Its [analysis](../../experiments/proto/rollback-consumed-pipe/analysis.md)
and adjacent [CSV](../../experiments/proto/rollback-consumed-pipe/measurements.csv)
cite retained compressed raw under
`results/px1-rollback-consumed-pipe-20261010a/` (failed host build) and
`results/px1-rollback-consumed-pipe-20261010b/` (passing KVM run).

A separate reader consumed none, one byte or the whole initial payload,
then acknowledged its observation before an injected EIO. Restoring all
four producer fields succeeded in all 72 cases, and every whole-request
retry reported success. Local-only restoration duplicated the full payload
in all 24 cases. Also draining unread output produced one copy only in
the eight cases with no prior consumption; all 16 consumed-prefix cases
still repeated that prefix. The 24 failures before any write supplied
one-copy controls. Readers received 136 extra bytes in 40 differing histories.

## Root cause

[Linux pipe reads](../../kernel/fs/pipe.c) copy bytes into the reader's memory
and consume queue state. Restoring a component-owned request does not undo
that other process's observation. A drain removes only unread bytes. A
reader that already consumed A from `ABCDEFG` retains A even if rollback
drains `BCDEFG`; a whole-request retry then produces `AABCDEFG`.

## Options and trade-offs

Restoring only private fields is cheap and omits the external effect.
Draining unread bytes adds I/O and repairs the tested no-consumption case,
but requires a parked reader and single writer and cannot retract consumed
output. Preventing any initial write supplies a clean control; choosing a
different failure point or postponing an ordinary Linux write can change
source behavior, so it is not a general compiler or runtime solution.
Keeping completed progress avoids replay but is a different recovery
contract from restoring the exact pre-request state.

## Decision and rule location

[Design P4/P5 and Safety](../design.md) own preservation of Linux-observable
behavior and failed-switch recovery. Exact restoration of local bytes alone
cannot establish that an already externally observed operation never
happened. This prototype implements no product rollback rule.

Rollback intervals measured 30–280 ns without a drain and 0.42–2.42 us
with it. They include clocks and local instrumentation, exclude reader
handoffs, and establish no replacement bound. Native code and storage
remained resident; no BTF migration, actual component replacement or eBPF
admission was tested. Raw retains a guest watchdog read timeout and an
exact serial-row reassembly. The initial build failure has its own CSV
record and [buffer lesson](px1-reader-history-buffer-bound.md).

## Notice it early

Record a separate consumer's complete observation before and after rollback,
including partial consumption. Compare it with a genuinely executed
pre-effect failure control. Inspect retained progress and unread output
separately; restored fields and a correct final syscall result do not prove
that no earlier bytes escaped.

## Related lessons

[Cancellation and earlier pipe output](px1-work-cancel-pipe-history.md),
[completion-triggered duplicate output](px1-completion-retry-pipe-effect.md),
[rollback retains completed callback progress](px1-rollback-pending-work.md),
[repaired counts versus earlier returns](px1-rollback-final-count-versus-call-history.md),
[partial-effect entry replay](px1-entry-restart-partial-effects.md).
