# Memory XADD needs LOCK for shared old-value tickets

An unprefixed memory XADD does not promise unique returned old values under
contention. Giving it memory XCHG's implicit atomicity changes the source
operation; checking final memory alone also misses tickets already consumed.

## What happened

On 2026-10-10 [36a9efe5b](https://github.com/eunomia-bpf/ebpfos/commit/36a9efe5b22c3ca90b16d55467edca36b906d8b9)
published the [XADD ticket prototype](../../experiments/proto/archive/native-abi/xadd-memory-ticket-races/analysis.md), which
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

## Root cause

XADD's update and old-value result do not receive memory XCHG's implicit
locking. These native unprefixed trials expose different update/return
histories from the LOCK trials. The experiment does not isolate a forced
mid-instruction schedule. [Actual controls and disassembly](../../experiments/proto/archive/native-abi/xadd-memory-ticket-races/analysis.md).

The [primary XADD reference](https://cdrdv2-public.intel.com/789589/334569-sdm-vol-2d.pdf#page=25)
requires LOCK for its atomic memory form. This differs from
[memory XCHG's implicit locking](memory-xchg-is-atomic-without-lock-prefix.md).
A compiler must model each opcode's operand form and prefix, preserving
both old-value results and memory effects. Treating every memory exchange
instruction as implicitly atomic would erase these observed outcomes.
Private or externally synchronized operands are a different situation.

## Options and trade-offs

Adding LOCK makes the measured ticket interval unique but changes the
operation's source contract and measured cost. Retaining the actual opcode,
width and prefix preserves Linux's chosen synchronization, at more detailed
lifter/effect-model effort than treating all exchanges alike. Private or
lock-protected operands need their real surrounding protocol; one contended
counter cannot determine those cases. A BPF lowering must represent the actual
update, old value and ordering within supported typed storage and unchanged
stock checking; a KOperation remains one machine instruction. Neither product
route is exercised here. These are inferred design choices consistent with
P1/P3/P4, not a new permission or automatic strengthening rule.

Locked worker-batch medians are 42,970/40,340 ns at 32/64 bits versus
19,670/19,350 unprefixed, for 1,024 operations each. They include ticket stores,
dispatch, clocks and contention. The faster loop has different concurrency
results; these clocks supply no instruction-cycle or native/BPF overhead
claim. [Timing scope and retained outliers](../../experiments/proto/archive/native-abi/xadd-memory-ticket-races/analysis.md).

## Decision and rule location

[Design Compilation and Execution](../../docs/design.md) require faithful instruction
effects, synchronization and typed memory; [CONTRIBUTING.md](../../CONTRIBUTING.md) requires
honest unchanged-stock evidence. This native control publishes no compiler
lowering, new atomic primitive or verifier exception.

The README analyzes `results/px3-xadd-memory-ticket-races-20261010-01/`
(the failed host build) and `results/px3-xadd-memory-ticket-races-20261010-02/`
(the final KVM run). Adjacent [measurements](../../experiments/proto/archive/native-abi/xadd-memory-ticket-races/measurements.csv)
and [stream counts](../../experiments/proto/archive/native-abi/xadd-memory-ticket-races/ticket-streams.csv)
retain diagnostics, every trial aggregate and every worker summary.
Raw remains compressed and retained. All final expected counts, full returns,
narrow memory upper bits, guards and contexts pass. No BPF admission, compiled
replacement, fault/interrupt behavior or general concurrency proof was tested.
Timing outlier causes are untraced.

## Notice it early

Check opcode, operand form and prefix independently. Save every old-value
return and compare its complete multiset and worker sequence with final
memory; loss and duplicate counts need separate definitions. Include narrow
upper-register and upper-memory observations and retain failed host builds
separately from real KVM execution. [Independent audit and CSVs](../../experiments/proto/archive/native-abi/xadd-memory-ticket-races/analysis.md).

## Related lessons

[Memory XCHG implicit atomicity](memory-xchg-is-atomic-without-lock-prefix.md),
[atomic result layouts](atomic-result-aggregate-layout.md),
[store events versus final values](store-event-versus-final-value.md),
[removed no_llseek API](removed-no-llseek-fixture.md).
