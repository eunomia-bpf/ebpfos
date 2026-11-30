# NMI fault recovery: execution and source semantics

Final raw: `results/proto-nmi-faulting-read-20261011-03/`. Native, typed and
helper programs boot separately on the same existing Linux #63 image with KVM,
four vCPUs and 1 GiB RAM. Each mode has forty CPU/address cases, 64 NMIs per
case. [summary.csv](summary.csv) totals 2,560 calls per reader; [cases.csv](cases.csv)
retains all final cases and both earlier native runs. No isolated timing was
measured. This small fixture answers an execution-context question, not source
coverage, whole-image admission or a compiler performance comparison.

The module owns a `vmalloc` page, initializes nonzero and zero words, and checks
that its following guard page is unmapped. It holds that allocation until all
NMI callbacks return. The task sender holds RCU, disables preemption and IRQs,
and sends one self NMI at a time. The callback runs either the separately
compiled native body or the stock raw-tracepoint BPF entry. There is no task-side
BPF invocation, recursion-guard bypass or native call implementing the typed
load. The module is a test carrier, not a proposed KOperation or product entry.

Each body initializes sixteen volatile caller words. Its direct callee
initializes sixteen more, reads the requested address, checks both sets and
returns a scalar error count. The caller checks its own words after return.
Both separately compiled bodies use [body.h](body.h); their read primitives
and expected failure results differ intentionally. The native primitive is
an eight-byte MOV with Linux `EX_TYPE_UACCESS` exception-table continuation:
the fault skips the success-flag assignment, preserving its initialized
destination and flag. The typed program reads `timespec64.tv_sec` through
`bpf_rdonly_cast`; the running image's BTF supplies type ID 102408 and field
offset zero. This is an untrusted read, not a claim that the fixture contains
a live `timespec64` object. The helper program invokes the stock native nofault
helper as a comparison; it does not establish compiled Linux copy code.

The typed verifier trace identifies `untrusted_ptr_timespec64()` at its read.
Exported JIT function 2 contains `48 8b 78 00`, an eight-byte MOV from the
requested address at offset `0x1a0`, after the stock address-range check. The
helper's corresponding function calls its native helper at `0x189`. JIT exports
are split by their reported function lengths, rather than treating concatenated
allocations as one address range. Typed lengths are 50/1,252/1,353 bytes;
helper lengths are 50/1,271/1,346. The stock per-CPU private-frame prologues
remain intact. The experiment checks live words, not every saved machine register.

For every faulting invocation the callback observes changed CR2, demonstrating
that the page fault really occurred; it does not merely infer a fault from
zero. After NMI return, the interrupted task observes its captured pre-NMI
CR2 unchanged. IRQ, preemption, RCU nesting and page-fault-disable count remain
unchanged across each tested body. All 6,144 final faults preserve checked
locals and restore CR2; no timeouts, missing register frames or recursion misses
occur. Final kernel logs contain no BUG, WARNING, oops or panic. Frozen Linux
`arch/x86/kernel/nmi.c` saves `nmi_cr2` before callbacks and restores it before
clearing the active NMI state. That native protocol is still carrying these
compiled bodies. The experiment did not interrupt a page-fault handler between
its own fault and CR2 read, nor queue another NMI during exception return.

The native and compiled readers agree on all successful values. They disagree
on every failed read: the native sentinel `0x1122334455667788` and flag 1 become
zero without a fault result in the typed load, or zero with `-EFAULT` in the
helper. Thus stock fault recovery works in this NMI fixture but does not
preserve the tested source instruction's failure contract. Source lowering
must retain that contract, object lifetime and the complete NMI entry protocol.
The earlier [untrusted-read](../untrusted-btf-faults/analysis.md) and
[partial-copy](../../../../../archive/experiments/proto/archive/native-abi/nofault-copy-prefix/README.md) measurements established the
failure-result distinction outside NMI; this measurement closes only their
NMI execution gap.

All attempts are retained, with [attempts.csv](attempts.csv) and
[programs.csv](programs.csv):

| Raw directory suffix | Measured outcome | Change before next attempt |
|---|---|---|
| `20261011-01` | Native 2,560 calls pass. Typed load rejects `EINVAL`, `cannot return stack pointer to the caller`, after 347 verifier instructions; never attached or executed. | Replace void child return with its consumed scalar local-check count. |
| `20261011-02` | Native 2,560 pass. Typed admission passes at 780 processed instructions, but controller returns 5 before attachment: `.bss` and constant `.rodata` are both maps. Compiled execution absent. | Select the counters map by its distinct fixture extent. |
| `20261011-03` | All three guests pass. Typed 780 processed / 40 states; helper 819 processed / 42 states. | Final measured setup. |

The [return-register lesson](../../../../../archive/lessons/void-subprogram-return-register.md)
records the new compiler/verifier trap; the map-selection stop is a controller
error, not failed admission or execution. Run 02 and 03 use the same typed body;
only the controller's map selection changed. The helper guest was not started
in runs 01 or 02. The extracted zero errors describe each reader's explicit
contract, not native/compiled failure-result equivalence.

Each raw directory retains compressed source snapshots, module build and native
disassembly, BPF objects/IR/disassembly, controller, image configuration/compiler
record and guest command/serial/archive. Completed guest output includes case
tables, exit status, version, CPU data, kernel log, verifier trace and actual
admitted bytecode/JIT bytes. The final directory adds per-function JIT
disassembly and the extraction script. `artifacts.tar.gz` contains only small
owned binaries/IR, never canonical images, BTF or linked kernel IR. Prepared
headers are read from the existing frozen archive; build scratch is removable
only after this analysis and CSVs are committed and pushed. Raw primary output
stays retained.
