# Latch readers need copy selection and full-sequence validation

This prototype measures a reader protocol needed before splitting the
latched-tree loops in bpf_ksym_find. It answers whether an NMI can complete
a bounded-step lookup while its interrupted writer is paused, and whether
the low sequence bit is enough to validate a saved candidate.

Raw execution evidence is results/proto-latch-tree-nmi-reader-20261011/.
The guest's native/kernel.log.gz, guest-output.tar.gz, serial.log.gz and
completion.json.gz record one completed KVM invocation. The seven adjacent
CSVs total 138,723 bytes. Host compilation and LLVM inspection are diagnostics;
execution claims below come from this guest.

## Source and execution

The cached WK row, retained as wk-row.json.gz and
[selected-wk.csv](selected-wk.csv), reports bpf_ksym_find, ID 8355, 57
function instructions and 66 assembled load instructions, rejected with
“infinite loop detected at insn 8.” It is a historical cached stock verdict
from the selected results/wk-20261011T002309Z/ row, not a new load.
The recovered selected unit's LLVM loop inspection finds tree descent at
depth two inside the sequence-validation retry at depth one. The selected
unit, IR, cache record and loop diagnostic remain compressed. No whole-image
compilation, census or verifier batch ran.

The actual guest is native Linux
7.1.8-00269-gb809cfaaf37b-dirty #63 SMP PREEMPT_DYNAMIC, built October 3,
with GCC 13.3.0. QEMU 8.2.2 uses KVM, four vCPUs and 1,024 MiB.
[environment.csv](environment.csv) records the actual guest, compiler, CPU,
image path and invocation returns. All measured NMIs ran on CPU 2.
The existing image was used in place. Archived build headers match that
native build; the saved rbtree_latch.h is also byte-identical to the live
header read for this experiment. Native configuration and compile header,
used latch/seqlock headers, module bytes and disassembly remain raw.

source_find calls the unmodified header's latch_tree_find, with a private
exact-key comparator that records visited node keys. Linux's real
bpf_ksym_find instead supplies its symbol-range comparator and actual
symbol tree. This experiment isolates the common latch reader protocol;
it does not execute a live BPF-symbol registration lookup.

The module constructs private red-black trees with Linux's
latch_tree_insert, then inserts one new node or erases an existing node
with the actual __lt_insert/__lt_erase operations for each copy.
Nodes remain allocated for the entire run. Sizes are 1, 7, 31 and 127;
seven query values cover hits, the changed key, misses and ULONG_MAX.
Two repetitions deliberately retain duplicate query values in the one-node
case. A targeted APIC NMI interrupts the same CPU that issues the writer
sequence changes. The module pauses at these six boundaries:

| Stage | Writer position | Selected copy | Version seen |
|---|---|---|---|
| 0 | Before begin | 0 | Old |
| 1 | After begin, before changing copy 0 | 1 | Old |
| 2 | Copy 0 changed, before redirect | 1 | Old |
| 3 | Redirected, before changing copy 1 | 0 | New |
| 4 | Copy 1 changed, before end | 0 | New |
| 5 | After end | 0 | New |

These are boundaries around complete per-copy operations, not interrupts
inside individual red-black rotations. The writer is externally serialized
by this single private fixture. The handler performs no allocation or
logging. It checks actual NMI entry, IRQ state, registers and unchanged
preemption/RCU nesting, full sequence and writer progress across its calls.
Results are printed after the NMI returns and preserved from the kernel
ring buffer. The 2 MiB boot log buffer retains the complete record set.

## Reader cuts and results

The hand-written diagnostic has START, WALK, VALIDATE and DONE phases.
START reads the full sequence and selected root. WALK interprets the
embedded node with the saved sequence bit and performs one comparator/child
action. VALIDATE uses Linux's full-sequence retry read and barrier; a change
returns to START. Only DONE publishes the candidate to the controller.

The 24-byte cursor contains a current node pointer, candidate pointer,
unsigned full sequence and phase. The fixed root/key arguments and caller
RCU/NMI context remain outside it. This is not a total runtime frame-size
measurement. Separate native function calls execute at most 1, 4 or 16
actions each; all calls complete inside the same NMI. Pending is internal
progress, never a Linux NULL result or a scheduling/sleep operation.

[nmi.csv](nmi.csv) contains all 2,016 comparisons from 672 actual NMIs.
[stage-summary.csv](stage-summary.csv) groups them by writer phase and
budget. Every result and visited-node key sequence matches the source;
all context, sequence-change, writer-change, trace-overflow, early
publication and watchdog controls are zero.

| Actions per call | NMI comparisons | Pending returns | Largest call count |
|---|---:|---:|---:|
| 1 | 672 | 4,230 | 15 |
| 4 | 672 | 762 | 4 |
| 16 | 672 | 0 | 1 |

The largest source lookup visits 12 nodes; its stepped form uses 15 actions.
Calls and cursor size are measured native structure costs, not BPF call
cycles, emitted instruction counts or verifier proof work.
[metrics.csv](metrics.csv) retains the aggregate counts.

Three deliberately wrong controls distinguish required state:

* In 224 odd-sequence NMIs, a finite ordinary-seqcount-style wait reads odd
  for all 64 polls. The correct source and step readers still complete.
  No unbounded wrong wait is executed. The writer cannot advance on this
  interrupted CPU until the handler returns; converting odd to a wait
  would introduce that progress dependency.
* Looking up the other copy changes the answer in 40 of the 672 NMIs.
  Both copies remain valid private trees, so this diagnoses version
  selection without introducing a malformed or cyclic tree.
* In [validation.csv](validation.csv), each of 24 task-side readers is
  stopped with an old candidate at VALIDATE. One real complete insert or
  erase advances the full sequence by two while retaining its parity.
  The correct reader retries once and matches a fresh source lookup.
  The parity-only control publishes a wrong old candidate in all 24.
  The correct readers have 73 pending returns, zero early publication and
  zero watchdogs. The initial walk and resumed-call counts are separate.

## What the compiler still owes

A bounded action count does not justify truncating lookup or its retries.
The source distinction between latch selection and ordinary odd waiting
must survive loop recognition. A cut must retain full sequence and phase,
copy-dependent node interpretation, candidate lifetime, source ordering and
the caller's execution context. A lookup started before another CPU's
writer update also needs full validation and safe traversal; these
single-writer staged controls do not prove arbitrary SMP interleavings,
RCU reclamation, counter wraparound or real symbol-tree behavior.

No generic LLVM transformation, independent function contract, stock
admission, BPF entry execution or WK admission gain is established. The
measured cursor contains native pointers; transporting them through a
separately verified BPF function still needs valid typed pointer and field
contracts. The historical rejection remains unresolved by this prototype.

## Failed host attempt and retained evidence

[attempts.csv](attempts.csv) records an initial host module build failure:
a READ_ONCE-based RCU macro requires a field lvalue, and the prototype's
logging format omitted one unsigned field. Separate left/right field reads
and the corrected format fix these diagnostic mistakes. No guest ran from
that build. Its source, complete build log, runner traceback and scratch
archive are retained under the same raw directory with attempt-1-
prefixes. The successful build's missing MODULE_DESCRIPTION warning is
also retained; module load and removal both returned zero.

work.tar.gz retains the successful scratch inputs and artifacts; raw
logs are compressed. Scratch removal is permitted only after this analysis
and the adjacent extracts are pushed, and only after comparing scratch
bytes and membership against the retained archive. The existing
[sequence-writer preemption lesson](../../../../../archive/lessons/rcu-sequence-writer-preemption.md)
is extended with this measured latch case.
