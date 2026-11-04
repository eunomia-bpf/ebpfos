# Returned completion admits private sixteen-visit steps

A completion result carried through a direct return can change how the stock
verifier explores a private continuation loop. Less verifier work can coexist
with larger code, while another step size regresses.

## What happened

On 2026-10-10 [ece9f0872](https://github.com/eunomia-bpf/ebpfos/commit/ece9f0872ed639811b3bfbe344ba19aaef6e449e)
published the [returned-completion prototype](../../experiments/proto/archive/loops/bpf-private-continuation-return-flag/README.md), which
compared caller cursor/end reloads with an unsigned completion flag returned
from the step's captured values. Both forms initialize the same 24-byte private
stack state, stop after completion and retain identical finite outer ceilings.
One stock Linux 7.1.8 #10 KVM guest used LLVM 18.1.3/BPF v3 and unchanged budgets.

At step size sixteen, the reload form stopped at 1,000,001 processed instructions;
the flag form admitted at 166,191, with 4,397 total states, 385 peak states and
35 maximum states per instruction. Four-visit processed work fell from 193,363
to 90,157. One-visit work rose from 65,222 to 99,066 even as total/peak states
fell from 3,163/290 to 2,969/248. Both forty-visit forms exhausted the same work
budget; the flag form had a smaller peak but more total states in its explored
prefix. Failed counters do not estimate eventual work.

All 32,768 native and 20,480 admitted BPF final comparisons matched for every
count 0–255 across two recurrence cohorts, two target distributions and four
walk patterns. Failed BPF forms never executed. Raw remains compressed under
`results/proto-bpf-private-continuation-return-flag-20261010/`; the report and
adjacent CSVs retain counters, execution counts, code and failure excerpts.

## Root cause

Observed result transport changes both caller control flow and step code.
**Inference:** these changes alter contextual exploration; the retained successful
logs do not identify a particular pruning mechanism or isolate one instruction's cost.

The flag avoids two caller volatile reloads, but also changes generated step
code and its result. Entries shrink from 33 to 31 BPF slots. One-visit steps grow
from 36 to 42; larger steps grow from 55 to 60. Admitted larger flag programs
use 711 slots/4,115 JIT bytes, versus 708/4,103 for the admitted four-visit reload
program. Dispatchers have identical object bytes within pairs. The one-visit
step's frame grows from 8 to 16 bytes; larger steps retain 24-byte frames.

All steps retain a real physical pointer argument and static BTF linkage;
flag results are LLVM `i32` and BTF four-byte integers. This is caller-context
checking of private scalar state, not independent typed-pointer authority.
The failed logs stop in caller/step/dispatcher checking before independent
global recurrence validation, with work-limit messages and no memory rejection.
Successful logs discard detailed paths, so the measured aggregates do not
identify a particular verifier pruning mechanism.

## Options and trade-offs

Retaining the caller's reloads preserves that source observation sequence but
rejects the measured sixteen-visit form. Returning a Boolean preserves the
fixture's final results with fewer caller instructions and larger steps, plus
the measured one-visit regression. Returning the cursor is another available
interface; its behavior cannot be predicted from this flag control. A Linux
compiler must justify changing volatile reads, faults and intervening shared
state before choosing either interface. Automatic lowering would require more
effect and continuation analysis than this C fixture. Independent global steps
would require separate pointer contracts; these static pointer calls retain
caller-context checking. Runtime performance is unmeasured. These alternatives
fit the design only when Linux effects and unchanged stock checks are retained.

## Decision and rule location

Measure how progress is returned as well as where it is stored. A source-level
change in result transport can improve admission without shrinking compiled
code, but is not uniformly beneficial. Returning a cursor rather than a Boolean
is a distinct control worth testing; no universal step threshold follows here.

The same continuation/result writes remain in both forms. The flag uses captured
step locals instead of the caller's later volatile reads. Final snapshots do
not observe that read history or establish a general source-effect argument.
[Design Execution and Verification](../../docs/design.md) own faithful bounded steps
and unchanged stock semantics. No timings, fault/concurrency or lock/IRQ/RCU
proof, Linux lowering, source-function admission credit or WK gain is claimed.

## Notice it early

Compare returned progress, caller reloads, generated bodies and complete stock
work counters together. Preserve count-zero behavior, source effects and rejected
forms in the comparison; a lower state peak alone cannot establish admission.

## Related lessons

[early-completion control](px2-early-completion-does-not-uniformly-reduce-work.md),
[private state and nested work](px2-private-continuation-preserves-bounds-but-nests-work.md),
[public cursor domain](px2-bpf-continuation-needs-cursor-domain.md).
