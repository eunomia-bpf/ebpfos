# 8250 preparation: entry holders and refused-candidate cleanup

The compiled C runtime passes 272 ownership checks against the same policy
compiled natively and run in a separate KVM guest. Both guests deliver all
256 numbered BusyBox console records. The final complete run is
`results/rt-8250-prepare-20261015-04/`; its compressed logs, verdicts and guest
outputs back the [summary](data/summary.csv) and [checks](data/compiled-checks.csv).
There are **zero driver replacements and zero module switches** in this step.
The original driver handles every write. This closes preparation work before
the generic scheduler/BusyBox activation framework becomes RT's priority.

The only runtime change allows a manager to choose the storage capacity of
`ebpfos_program_batch` at compilation. Existing managers still default to eight
slots. This manager reserves 129 slots, matching WK's selected 8250 functions.
Its C load and reverse cleanup routines go through the retained project LLVM
pipeline into eBPF. Stock verification processes 5,858 instructions with the
unchanged 1,000,000 limit: [verifier extract](data/verifier.csv). No kernel,
verifier, KOperation, source function or call-path mechanism changes.

The two-instruction candidates are load controls, not translated 8250 bodies.
They are never attached. The final [ownership history](data/compiled-candidates.csv)
shows 129 successful loads, an ENOSPC refusal with every journal byte unchanged,
full release, then 128 fresh loads. A replacement attachment to the actual
`serial8250_type` entry refuses with `replacement requires a scalar or void
result`, processing zero instructions. The compiled journal closes all 128
descriptors immediately, retaining the original EINVAL and no cleanup error.
A retry reuses descriptor 9; stale cleanup returns ESTALE without changing its
ownership. The native policy follows the same transitions, reusing descriptor 5.
Every released descriptor is checked EBADF. No pre-update state is restored.
Close-failure recovery and physical program retirement are not measured.

In the final trial the refused load plus 128 closes takes **0.708 ms** in the
compiled policy and **0.723 ms** natively. These are single observations of
candidate cleanup, not switch latency. Earlier completed control trials vary
substantially, including 31 ms: [all completed policy attempts](data/attempts.csv).
No ordinary source-call cost or zero-overhead conclusion follows from them.

BusyBox alternates writes through `/dev/ttyS0` and `/dev/kmsg`, draining tty
output between channels. It has delivered bytes before candidate preparation
starts and remains live after rollback. Each guest delivers 128 records on
each channel exactly once: [native](data/native-console.csv),
[compiled](data/compiled-console.csv). Their completion files and all ownership
checks agree. Native Linux runs separately on the same four-vCPU, 1-GiB RT L1
image, SHA256 `a97dc24dffb5fd5e71d5ea08705c36aeb427b4544efc8cda1046dc99734d15f7`.
The retained runtime compiler has source key
`b2bffcd53844efed27fe59b021d1e4e48a343a46d40293f8082fa5b34a1fd6b5`, recorded
revision `88fc8c5140a0a1d7357b0bb516d4eae481ab1396`; the raw compiler record
retains each actual tool digest. This is distinct from WK's canonical compiler
and image. Neither identity substitutes for execution or admission.

The C++ entry planner links five unmodified, retained RT 8250 source units and
reads the RT image BTF. All 129 WK-selected functions occur in these units:
[source membership](data/source-members.csv). It reports 96 function references
to 87 distinct functions, including compiler addressability records; these are
not 96 live registrations. The [entry table](data/entries.csv) identifies 21
selected `serial8250_pops` slots, `univ8250_console.write`, and the actual
`request_threaded_irq` callback argument. It also records mutable operations
table copies and 288 unresolved indirect call sites:
[holders and open calls](data/holders-and-open-calls.csv). Outside callers are
explicitly unscanned. This is an entry plan, not a complete effect ledger,
all-user drain, typed publication manifest or layout migration.

The actual interface accepts integer or void BTF results. The plan separately
records the pointer result of `uart_ops.type` and enum result of
`serial8250_interrupt`, both unsupported by that interface. The IRQ and inner
console-write bodies also stop compilation at unresolved indirect dispatch.
WK's historical cut compiled 56/129 functions and prepared 47 load objects,
then was superseded by the scheduler before admission completed. Its
[129 saved rows](data/wk-functions.csv) claim no admitted functions. Runtime
entry refusal and WK compilation failure are different contexts and causes.

Earlier raw roots remain compressed and are not discarded:

- `results/rt-8250-prepare-20261015-01/`: interrupted readers, the wrong folded
  struct field names, and a first native load refusal caused by omitted
  `BPF_F_SLEEPABLE`. Its failed fixture left a writer interleaving with result
  transport; the recovered output is diagnostic only. Cleanup now stops that
  child on failure.
- `results/rt-8250-prepare-20261015-02/`: both ownership policies pass, but tty
  lines 123 and 125 interleave with printk on the original driver. The workload
  now drains tty output before the next channel; it does not assume line
  atomicity between the two interfaces. The interrupted partial plan remains.
- `results/rt-8250-prepare-20261015-03/`: both policies and all serial records
  pass, but WK retires the superseded preparation before the reader opens it.
  A separate retained-source plan succeeds; the full harness is rerun as 04.

The first planner also repeated the known folded-LLVM-type trap: matching size
and offsets still assigned timer-related field names to `univ8250_driver_ops`.
It now starts from a unique BTF variable and carries its actual type through
the aggregate; absent, ambiguous or mismatched evidence retains numeric slots.
The [12 host checks](data/planner-checks.csv) include that real wrong-name case,
void/enum/pointer results, nested offsets, IRQ registration, copies and unresolved
calls. Aggregate membership is memoized and only selected bodies materialize.
These checks describe source holders and do not grant pointer authority.

Whole-driver activation, immutable linked closures across its entries,
quiescence of IRQ/timer/work users, effect rebinding and incompatible layout
migration remain open. The next framework must activate admitted source bodies
through their existing callers and automatically report differential failures
and per-call timing; load controls receive no running-in-place credit.
