# Carrying cursor reduces verification work while enlarging code

Passing progress directly across private calls can reduce stock verifier work
without reducing code size or changing admission. State counts and processed
instructions need not move together.

## What happened

On 2026-10-10 [370e2e1b0](https://github.com/eunomia-bpf/ebpfos/commit/370e2e1b0)
published the paired controls and their complete stock/native evidence.
The [carried-cursor prototype](../../experiments/proto/archive/loops/bpf-private-continuation-carried-cursor/README.md)
pairs private steps at sizes 1/4/16/40. Both callers pass captured end, initialize
a 24-byte continuation and compare unsigned cursor returns against end. The
carried form also passes cursor, initially zero and then the previous returned
value, instead of reading it from private volatile state. Both retain step
state/result stores, final publication and direct static call ceilings
255/64/16/7. LLVM 18.1.3/BPF v3 ran in one stock Linux 7.1.8 #10 KVM guest with
unchanged budgets.

Carrying cursor reduces processed work from 72,421 to 68,460 at one visit,
76,219 to 62,246 at four, and 160,559 to 112,768 at sixteen. Both forty-visit
forms still stop at 1,000,001. The four- and sixteen-visit carried forms have
more total states (3,203 versus 3,014; 4,675 versus 4,456) despite lower
processed work. The one-visit carried form has more peak states (290 versus
270). Failed prefixes do not estimate eventual work or support a cost delta.

LLVM and BTF retain two step arguments for reload (pointer and four-byte end)
and three for carry (plus four-byte cursor). The caller initializes the return
register to zero and copies it into the third argument register before each
call. The step replaces the cursor field load with a register move; register
allocation and zero-extension moves also change. Entries grow 32→34 BPF slots
and steps grow 36→37 or 56→57. Local frames remain 24 bytes for entries and
8/24 for steps; dispatchers have identical object bytes within pairs. Thus this
is not an isolated load-cost measurement or an identified pruning mechanism.
Successful level-one logs retain aggregates rather than detailed paths.
Both failures exhaust work during contextual checking before independent
global recurrence validation, without a memory rejection.

All 32,768 native and 24,576 admitted BPF final comparisons match across counts
0–255, two recurrence cohorts, two target distributions and four walk patterns.
Rejected BPF forms never execute; no timing was collected. The report and
13 adjacent CSVs cite compressed raw under
`results/proto-bpf-private-continuation-carried-cursor-20261010/`.

## Root cause

The physical scalar argument and register/value flow change along with the
private load. Observed state and work counters disagree in direction;
inference: they summarize different parts of contextual exploration, not
one isolated load's cost. The logs do not identify a pruning mechanism.
[Paired code and counters](../../experiments/proto/archive/loops/bpf-private-continuation-carried-cursor/README.md).

## Options and trade-offs

These alternatives are inferred. Reloading cursor keeps a smaller BPF
interface and code but costs more measured checking work in the admitted
forms. Carrying it retains those admissions and lowers work, at the expense
of larger code and another scalar argument. Carrying index as well requires
its own measurement: the [packed control](px2-packed-progress-loses-small-step-admission.md)
loses the smaller admissions. There is no monotonic benefit from removing
private reads. Capturing a source value is justified only when it preserves
Linux's observable accesses; final snapshots do not show that for arbitrary
volatile Linux storage. More fixture/proof work is needed before a generic
lowering, consistent with [Design P2/P3/P4 and Execution](../../docs/design.md).

No timing was collected, so none of these choices has a demonstrated runtime
advantage. Stock call/loop limits remain unchanged; a private static call
supplies no independent verification budget or public pointer authority.
[Measured scope](../../experiments/proto/archive/loops/bpf-private-continuation-carried-cursor/README.md).

## Decision and rule location

The [prototype](../../experiments/proto/archive/loops/bpf-private-continuation-carried-cursor/README.md)
retains both interfaces, verdicts, code and final comparisons. No product
rule is selected. The design owns faithful bounded-step effects and stock
admission; forty-visit checking and a Linux lowering remain open.

## Notice it early

Measure actual progress transport and emitted code rather than expecting
fewer private reads to imply fewer instructions or an admission gain. These
synthetic final snapshots do not justify removing a Linux volatile read or
establish read/write history, faults, concurrency, lock/IRQ/RCU continuation
safety, independent pointer authority, a compiler rule or WK gain.
[Design Execution and Verification](../../docs/design.md) retain those obligations.

## Related lessons

Related: [scalar end](px2-scalar-end-restores-private-sixteen-visit-admission.md),
[cursor returns](px2-returned-cursor-shrinks-code-but-loses-sixteen-visit-admission.md).

The subsequent [packed-progress run](../history/data/proto-bpf-private-continuation-packed-progress-20261010.md) carries index as well as cursor by packing both into a 64-bit return. Its [stock verdicts](../history/data/proto-bpf-private-continuation-packed-progress-20261010.admission.csv) lose admission at every smaller tested step while cursor-only controls reproduce admission; both large forms still exhaust work. Native final comparisons pass, but packed BPF never executes. Removing another private volatile read and combining progress into one word therefore supplies no monotonic verifier improvement. Return width, argument/value flow and emitted code change together; the observed rejection does not identify an isolated mechanism or justify the source-effect transformation.

The [byte-progress follow-up](../history/data/proto-bpf-private-continuation-byte-progress-20261010.md) returns cursor and index in two byte fields of an unsigned word, then masks each decoded field. Its [verdicts](../history/data/proto-bpf-private-continuation-byte-progress-20261010.admission.csv) still exhaust stock work for every tested step size, as do the wide packed controls. Native final snapshots agree; no BPF form executes. The fixture's captured end and masked index keep both progress values within those byte fields, but compact return storage and explicit caller masks do not restore admission. Failed prefixes do not establish eventual work or a checker mechanism.
