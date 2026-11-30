# A nonzero divisor can still raise divide error

DIV/IDIV consume a two-word dividend and require the quotient to fit one
word. Preserving only a scalar quotient and a zero-divisor check loses
nonzero-divisor exceptions and the independent remainder/register results.

## What happened

On 2026-10-10 [a4b6ec06](https://github.com/eunomia-bpf/ebpfos/commit/a4b6ec06e6738f763eb7182852ec5c2edbf2298d), the [native divide control](../../experiments/proto/archive/native-abi/divide-error-results/analysis.md)
ran 768 unsigned/signed 64-bit instruction cases in a four-vCPU KVM guest,
including 384 actual hard-timer calls. All expected outputs, exception counts
and context checks passed; the guest exited zero.

Of 384 recovered faults, 128 had a zero divisor and 256 overflowed the
quotient with a nonzero divisor. Every fault reached divide-error vector 0,
with one stock die-notifier observation and kernel error argument 0. Both
original dividend registers survived in the exception frame and after the
status-only continuation. All 384 successes returned the expected quotient
and remainder, including 128 valid zero results. A high word of one divided
by two produced quotient 2^63; omitting that word would instead give zero.

Raw `results/px3-divide-error-results-20261010-01/` retains the native module,
disassembly, unchanged console and recovered archive. Its README analyzes
all cases and exact transport repair; the adjacent
[775-row CSV](../../experiments/proto/archive/native-abi/divide-error-results/measurements.csv)
retains the original decoder error. Independent Python integer arithmetic
validated both results and range classification from the captured operands.
No compiled component or BPF admission ran.

## Root cause

The [Intel DIV](https://cdrdv2-public.intel.com/812383/253666-sdm-vol-2a.pdf#page=434)
and [IDIV](https://cdrdv2-public.intel.com/812383/253666-sdm-vol-2a.pdf#page=609)
references use the full RDX:RAX dividend, with distinct signed/unsigned
quotient ranges. Both zero division and an out-of-range quotient cause #DE.
It supplies no hardware error code. The image-revision
[trap handler](https://github.com/eunomia-bpf/ebpfos-linux/blob/b809cfaaf37b/arch/x86/kernel/traps.c)
passes zero, so that observed argument cannot distinguish the two causes.

The stock default exception table redirects execution to the fixture's
status-only continuation. The recovered register pair remains the inputs;
it is not a quotient/remainder. Arithmetic flags are undefined and were not
used. The observer returns `NOTIFY_DONE`, leaving handling/fixup unchanged.

## Options and trade-offs

Using one scalar divide and testing divisor!=0 is inexpensive but misses
both the high-word contribution and overflow faults. Preserving the full
operands, quotient range, remainder and fault continuation is a larger
compiler obligation. Precondition proofs can establish that a fault is
impossible for a particular source use; they cannot make the tested faulting
instruction a successful operation. This prototype implements no compiler
solution or verifier extension. Native timings include observer/recovery and
a 332.670 µs outlier; no compiled performance result follows.

Retaining both register inputs and exception sequencing adds compiler analysis/control effort under [Design P2/P3/P4](../../docs/design.md). A proof that the actual source use cannot fault can reduce emitted work, while a runtime divisor check does not supply static quotient bounds or preserve overflow exceptions. Changing the stock verifier is not an option for erasing these effects; native register evidence supplies a differential target, not implemented admission.

## Decision and rule location

[Design P4 and KOperations](../../docs/design.md) own faithful instruction and
exception semantics. The result records a native differential target,
without a WK fix, new runtime check or admission rule.

## Notice it early

Include a nonzero divisor whose quotient overflows and a valid dividend with
a nonzero high word. Capture both register inputs, exception-frame values,
output registers and status. Test signed −2^63/−1 beside valid −2^63/1 and
positive +2^63/1; the same low register bits can mean different full dividends.
Record live notifier IF separately from saved caller IF. This bounded test
covers register DIVQ/IDIVQ, not invalid C division, memory-source fault
precedence, narrower widths, NMI or general lowering correctness.

## Related lessons

[Fault result and status](fault-semantics.md),
[conditional-move effects](cmov-predicate-versus-source-and-upper-bits.md),
[instruction machine effects](machine-flags-and-atomicity.md).
