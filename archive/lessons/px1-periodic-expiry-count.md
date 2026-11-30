# One periodic timer notification contained several expiries

Periodic timer readiness is not a count of elapsed periods. A replacement can restore phase while still losing the progress encoded by the next read’s expiry count.

## What happened

On 2026-10-10 [eab7c143](https://github.com/eunomia-bpf/ebpfos/commit/eab7c143) compared recreated timerfds with a separate unread native Linux reference in four-vCPU KVM. After retaining one expiry and pausing 350 ms over three 100 ms deadlines, phase-preserving reads returned three. Adding all three matched reference total four in eight cases; treating readiness as one reported two and lost two expiries in eight controls. Restarting from now separately reported two versus reference five and shifted phase. All 32 expected cases passed; reads were bracketed within the same original period. Evidence: [the report](../../experiments/proto/archive/runtime/periodic-timer-count/analysis.md), `results/px1-periodic-timer-count-20261010a/console.log.gz`.

## Root cause

Linux timerfd advances a periodic expiry past current time and includes missed periods in the read count. A readiness notification only promises read progress.

## Options and trade-offs

Retaining phase, period and accumulated/returned counts preserved this timerfd behavior with modest state-transfer work. Restarting the interval changes phase; counting one readiness undercounts progress. Replaying every missed kernel callback would be a different, potentially wrong policy for timers that coalesce or discard work. P4/P5 need source-specific semantics, and stock-admitted compiled runtime work remains open. This native process control replaced no kernel code and supplies no call-cost or retirement proof.

## Decision and rule location

[Design Safety](../../docs/design.md) owns abstract-state and effect preservation. The serial split by a kernel notice was repaired in analysis with both raw fragments retained, following [guest-output attribution](interleaved-serial-records.md).

## Notice it early

Compare against a real unread source timer, retain exact returned counts, and bracket observations to exclude an extra period. Distinguish notification, elapsed expiry and callback multiplicity.

## Related lessons

[px1 timer deadline state](timer-lifetime-and-deadlines.md#px1-timer-deadline-state), [px1 overdue timer notification](timer-lifetime-and-deadlines.md#px1-overdue-timer-notification), [px1 work enqueue not request](delayed-work-and-queue-retirement.md#px1-work-enqueue-not-request).
