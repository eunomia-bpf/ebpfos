# Memory XADD needs LOCK for shared old-value tickets

The [XADD ticket prototype](../../experiments/proto/xadd-memory-ticket-races/README.md)
executes 262,144 native operations in a real four-vCPU KVM AMD guest.
Each of 32 LOCK trials returns the complete `0..4095` interval exactly once
and finishes with counter 4,096. All 32 unprefixed trials lose increments
and duplicate returned tickets: 91,925 lost increments and 91,180 duplicate
occurrences in total. The full 2-MiB ticket export is retained and independently
audited, not inferred from final memory alone.

Six narrow and ten wide unprefixed trials return values at or above the final
counter. There are 1,050 such observations. Wide worker streams additionally
have 256 repeated ticket occurrences within individual sequential streams
and four adjacent decreases. Those frequencies are measured, not a bound
for other schedules. Final memory does not describe all old values already
observed by callers; loss counts and duplicate-return counts are distinct.

The [primary XADD reference](https://cdrdv2-public.intel.com/789589/334569-sdm-vol-2d.pdf#page=25)
requires LOCK for its atomic memory form. This differs from
[memory XCHG's implicit locking](memory-xchg-is-atomic-without-lock-prefix.md).
A compiler must model each opcode's operand form and prefix, preserving
both old-value results and memory effects. Treating every memory exchange
instruction as implicitly atomic would erase these observed outcomes.
Private or externally synchronized operands are a different situation;
adding LOCK changes effects and costs.

The README analyzes `results/px3-xadd-memory-ticket-races-20261010-01/`
(the failed host build) and `results/px3-xadd-memory-ticket-races-20261010-02/`
(the final KVM run). Adjacent [measurements](../../experiments/proto/xadd-memory-ticket-races/measurements.csv)
and [stream counts](../../experiments/proto/xadd-memory-ticket-races/ticket-streams.csv)
retain diagnostics, every trial aggregate and every worker summary.
Raw remains compressed and retained. All final expected counts, full returns,
narrow memory upper bits, guards and contexts pass. No BPF admission, compiled
replacement, fault/interrupt behavior or general concurrency proof was tested.
Timing outlier causes are untraced.
