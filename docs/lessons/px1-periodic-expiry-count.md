# One periodic timer notification contained several expiries

The native KVM [periodic-timer-count prototype](../../experiments/proto/periodic-timer-count/README.md)
used Linux timerfds with identical 100 ms phases. It retained the component's
first count, replaced that timer across a 350 ms pause, and compared progress
with an unread native reference. Restoring the phase produced a read count
of three; adding all three matched the reference total of four in eight
cases. Counting just one notification reported two and lost two expiries
in eight negative controls. Evidence:
`results/px1-periodic-timer-count-20261010a/console.log.gz`.

## Cause and trade-off

Linux's `timerfd_read_iter` forwards a periodic timer past the current time
and includes missed periods in the returned expiry count. Readiness indicates
that a read can progress, not that exactly one period has expired. The source
behavior therefore survives this replacement only when the elapsed-period
count is retained along with the phase. Rearming one interval from now instead
reported two versus the reference's five and shifted phase by 50.36–50.80 ms
in eight other negative controls. This extends the
[one-shot deadline finding](px1-timer-deadline-state.md) with periodic progress.

Comparisons bracketed the resumed and reference reads within one original
period. The reference was a real Linux timerfd, not just a count calculated
by the prototype. One final serial record was split by a kernel stack-depth
notice; both fragments remain in the compressed console and the analysis
records its exact parsing repair, following the existing
[guest-output lesson](guest-output-attribution.md).

State transfer was manual and callbacks remained Linux's own timerfd code.
All descriptors were closed after each case. This establishes neither code
retirement nor a rule to replay every missed timer callback: different source
timers may coalesce, discard, signal or account for missed periods differently.

## Existing rule

[Design Safety](../design.md) owns abstract-state preservation and effect
rebinding. This supplies native periodic accounting evidence for that rule;
it adds no product runtime or admission rule. LS owns the lesson index.
