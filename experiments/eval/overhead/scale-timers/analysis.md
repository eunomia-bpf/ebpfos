# Converter costs during matched absolute timer requests

ktime_expiry_to_cycles now has 1,125 common sampled argument classes across
eight separate native/compiled KVM boots in two reversed run orders. All 24
workload windows pass, the binding activates/restores, 6,144 call samples are
retained and observer recursion losses are zero. This adds one body comparison:
the union becomes 192/266 common non-suspended functions, 196 sampled and 207
active across separate protocols. Two more have suspended-only comparisons,
giving 194 with any matching observed span; 72 still lack one.
[Costs](scale-functions.csv), [each repeat](scale-function-repeats.csv).

The C++ client makes 64 CLOCK_MONOTONIC absolute sleep requests per window,
at two-millisecond intervals, starting at second 10/11/12 plus 123,457 ns.
Timer slack is set to one ns. The offset separates the requested times from
periodic tick deadlines. All 1,536 request records match native/compiled
deadlines and request numbers; every wake occurs at or after its deadline and
inside the actual workload window. Missing records, changed deadlines and
early wake claims refuse report generation. [Every request](scale-timer-requests.csv),
[explicit fixture join count](scale-timer-fixture-summary.csv).

This image uses the TSC clock source, but has high-resolution timers disabled,
NO_HZ_IDLE disabled and a 250 Hz periodic tick. Clock reading and timer delivery
are separate. Actual converter inputs are periodic clock-event expiries during
the job; **zero matched classes equal the unrounded requested deadline or its
one-nanosecond slack endpoint**. No direct request-to-body pairing is claimed.
The measured classes match the real converter's clock ID, exact expiry scalar,
output-pointer NULL state, CPU, window and suspension state. Mutable timekeeper
contents and retry counts are not equated. The client is a means of obtaining
common real-entry inputs, not a direct synthetic invocation of the converter.

The first repeat has native/compiled body class medians 280/410 ns; the second
has 260/240 ns. All-class medians are 260/240 ns. Both copies remain visible;
the ranking reversal prevents a fixed compiler-tax or speedup claim. Actual
roots grow 47→201 instructions/169→787 bytes, four→23 conditional branches and
zero→15 stack-memory instructions. Both contain two backward branches; the
compiled root adds two JIT loop-check calls, with nine IR loop-state mentions
and zero outlined loop-context bytes. There are no real native callee boundaries
or explicit NULL guards. [Code counts](scale-code-counts.csv),
[decoded edges](scale-code-edges.csv). This identifies loop-check and code
generation work without assigning the entire observed difference to either.

Wake lateness ranges from 0.048 to 130.058 ms across native and compiled arms;
the raw records preserve it. Ordinary whole-job ratios 0.996/0.999 largely reflect
waiting for fixed deadlines and each window's start time. They are not throughput
or ordinary call-overhead measurements. Body spans include probes; probe
disturbance is not subtracted. [Windows](scale-workloads.csv),
[whole-job ratios](scale-workload-ratios.csv).

All report and code CSVs replay byte-for-byte. Eighteen distinct report controls
pass (the task and timer suites overlap on nine earlier controls).
[Readback](readback.csv). A separate four-boot pilot uses the earlier unshifted
deadline and one-in-eight entry sampling, passes four windows and retains 1,024
samples; its prices/counts remain separate. [Pilot](pilot-summary.csv).
The main comparison/diagnostic total is now 76 boots/1,140 checked windows,
excluding pilots, source admission and refused attempts. Source annotations: **0**.
No compiler rule, native registration, verifier semantics or budget changes.

Raw is `results/u-overhead-timers-20261019/{pilot,primary}/`, with exact source,
inputs, commands, clock checks and compressed KVM serial/output. `report-inputs.zip`
freezes the actual report modules/tests. The single source body, prepared IR and
authority remain in `results/u-overhead-scale-20261019/derived-ir.zip`; the actual
object/table are also frozen in each run's input ZIP. Canonical whole IR, BTF and
images are referenced in place. These are partial-kernel measurements.
