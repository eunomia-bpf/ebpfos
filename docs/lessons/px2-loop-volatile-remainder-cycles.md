# Sharing remainders saved measured cycles while adding text

Smaller shared effectful bodies can reduce the remainder penalty, but
source call counts alone do not predict the resulting machine performance.

## What happened

The 2026-10-10 [prototype and analysis](../../experiments/proto/archive/loops/loop-volatile-remainder-cycles/README.md),
[summary](../../experiments/proto/archive/loops/loop-volatile-remainder-cycles/results.csv),
[paired differences](../../experiments/proto/archive/loops/loop-volatile-remainder-cycles/paired.csv),
[all samples](../../experiments/proto/archive/loops/loop-volatile-remainder-cycles/samples.csv),
[admission](../../experiments/proto/archive/loops/loop-volatile-remainder-cycles/admission.csv)
and [function sizes](../../experiments/proto/archive/loops/loop-volatile-remainder-cycles/functions.csv)
record unchanged stock Linux 7.1.8 #10 in one-vCPU/4-GiB KVM, with the same
C source built native/BPF v3 at O2 by Clang/LLVM 18.1.3. Raw:
`results/proto-loop-volatile-remainder-cycles-20261010/`.

A bound-127 recurrence writes a volatile field after every update. The
previous sixteen-step helper retains per-step calls for the remainder;
this control also shares eight-, four- and two-step bodies. Inline code
is the third control. All three loaded. All 2,424 timed batch sums and
final fields matched the independent oracle with unchanged inputs.

Paired group-minus-new BPF savings are 9.986 hardware cycles/input on
mixed inputs (middle half 9.142–11.108; 92/101 positive) and 32.834 on
remainder-only inputs (32.091–33.513; 97/101 positive). Mixed still costs
5.578 above inline. Source helper calls per mixed 1,024-input batch fall
from 7,808 to 4,416; remainder-only calls fall from 9,984 to 3,200.

JIT text grows 1,040 to 1,337 bytes. The recurrence saves 88 bytes, while
three new helpers add 385. Translated slots grow 186 to 218. Processed
instructions rise only 98,626 to 98,666, with total/peak states unchanged
at 5,510/379; the entry loop dominates. All emitted BPF stack sizes are
zero, while actual JIT helpers still set up and tear down machine frames.

Whole-group inputs make the same 4,992 helper calls and never call any of
the new remainder helpers, yet the new BPF placement is 3.101 cycles/input
slower (middle half 1.919–4.207; 82/101 pairs slower). Native's corresponding
middle half spans zero. That result prevents treating fewer source calls
as a complete timing model.

## Root cause

Disassembly shows retained volatile stores, one map-address load per shared
body, and ordinary JIT calls/returns. Sharing more updates amortizes those
calls and loads. It also adds text and changes branch/code placement. Native
keeps a table-based caller and final odd-step tail jump, while BPF keeps a
branch tree and calls/returns. The precise cause of the whole-group penalty
was not isolated; code/data addresses, register allocation, entry/counter
glue, host scheduling and frequency remain confounders.

## Options and trade-offs

Inlining avoids helper ABI work; sharing more bodies trades text for fewer
calls. Which wins depends on the input distribution and actual generated
code. This control does not establish a compiler policy, WK admission gain,
universal call price or whole-kernel speed. Aggregate matching values do
not prove individual store events, faults or concurrent observers.

Preserving each source volatile update keeps the tested final-value contract but does not prove every intermediate observation. Dropping updates for arithmetic folding would change that contract. All three forms still need unchanged stock admission; division of source work into helpers affects proof work and machine frames independently. The options fit [Design P2–P4/P6](../design.md), with no measured compiler-policy or whole-image benefit.

## Decision and rule location

[Design](../design.md) owns faithful compilation and native comparison;
[AGENTS.md](../../AGENTS.md) owns unchanged verification and real evidence.
No new rule or product change follows. All samples, including eight negative
baseline-adjusted cycle samples, remain. No perf multiplexing was observed;
hardware cycles and TSC ticks remain separate. Clocksource was unobserved.

## Notice it early

Keep controls that execute zero remainders as well as remainder-heavy and
mixed inputs. Report full function text, paired distributions, actual call
shape and stock admission separately from source event accounting.

## Related lessons

[Sixteen-step timing](px2-loop-volatile-cycles.md),
[performance attribution](performance-attribution.md),
[native tail calls](px2-native-tailcall-comparison.md),
[store events versus final values](store-event-versus-final-value.md).
