# A failed native nofault copy did not retain its initialized destination

A nofault copy and a hand-written faulting MOV need not have the same failure-value contract. Initializing the caller's destination does not establish what a native copy's error path will write into it.

## What happened

On 2026-10-10 [dc2df0a4](https://github.com/eunomia-bpf/ebpfos/commit/dc2df0a4), run 01 of the [nested page-fault scope prototype](../experiments/proto/archive/native-abi/nested-pagefault-scopes/README.md)
768 native eight-byte `copy_from_kernel_nofault` calls against a guard or a
crossing address left destination value `1`, despite its initialization to
`0x1122334455667788`. Twelve native case checks failed; all measured fault
counts and compiled context observations still matched. The oracle had
borrowed the preceding hand-written MOV's destination contract.

## Root cause

Disassembly of the actual GCC 13.3 test image shows its u64 load at function
offset `+0x39`; the error path at `+0x97` stores RAX into the destination,
decrements `current->pagefault_disabled`, and returns `-EFAULT`. The source
uses an asm-goto output through `arch_get_kernel_nofault`; exception recovery
need not supply that output with the caller's initializer. This is an
observed image behavior, not a portable promise that every failed copy writes
`1`, and not a diagnosis of a new kernel bug.

On 2026-10-11 the same assumption recurred while testing an MC rule that
discards outputs unused on an asm-goto exit. The U-prepared canonical
`copy_from_kernel_nofault` IR instead stores all three remaining output-only
MOV results on their fault edges: i64 through a PHI in block 21, i32 in block
32 and i16 in block 44. Neither the baseline nor candidate compiles that
unit; both retain the incoming-register refusal. A different caller which
discards the goto output passes 1,024 separate native/eBPF KVM pairs, but
that caller cannot repair this source. The candidate was withdrawn.
[Analysis and CSV](../../experiments/p-asm-files/BATCH.md) cite
`results/p-goto-output-20261011.tar.gz`, including `core-original.ll`, both
scoped compiler logs, the withheld patch and the differential logs. Actual
faults and the original copy were not executed in this control.

The later focused WK `020934` replay with selector-read image `7b676bf60`
confirms the same three observed fault stores and `unbound.register.8` stop.
The initial diagnostic idea repeated the already-withdrawn candidate;
reading this existing lesson and the complete source uses stopped it before
any product edit or differential rerun. The six existing direct/PHI controls
pass. [Readback CSV](../../experiments/p-asm-files/callbr-output-readback-20261011.csv)
and `results/p-callbr-outputs-20261011.tar.gz` retain the scoped compiler log,
source function and actual image/plugin identities. No new admission follows.

## Options and trade-offs

The October 11 [core nofault handoff/CSV](../../experiments/v-verifier/NOFAULT-HUB-20261011.md)
reads WK `210138`: the pushed late-output allocation now emits the standalone
original at 91 instructions. Its input memory address defines the shared
register on a fault; narrow results keep its low bits. Six direct/PHI late
outputs accept, while six early-clobber variants remain unbound; four host
methods pass. The old negatives incorrectly treated every untied output as
unbound. A second assertion incorrectly demanded the root `%src` spelling
inside a real MC helper; matching the preserved helper argument fixes that
control without changing product code. The withheld narrow fast-path variant
has equal instruction count but different bytes, so supplies no new gain.
WK's linked copy still stops at GS-relative current-task storage before its
own body is checked; the two actual callees admit. Raw controls, failed
assertions and paired scoped objects remain in the cited archive. The existing
8,192-pair bounded-reader differential does not execute arbitrary-address
faults or the complete original copy.

The subsequent source-ABI screen finds a separate constraint: decoded MOV
read footprints describe accesses, not the extent of the advancing source
object. Existing [KOperation reader controls](../../tools/componentizer/tests/test_btf_koperation_readers.py)
retain a bounded pointee and decline void-input promotion; zero-byte
untrusted memory cannot satisfy the typed MOV proof. The copy's observed
fault-address bits also reach an opaque advancing destination rather than
the complete scalar output slot required by the numeric-use profile.
[Handoff and CSV](../../experiments/v-verifier/NOFAULT-HUB-20261011.md)
record this source inspection, with no new execution or caller rejection.

Run 02 records native status explicitly and checks copy data only on success.
All 1,536 native and 3,072 compiled reads then satisfy their separate contracts.
The BPF helper returns zero/error because `bpf_probe_read_kernel_common` in
`kernel/include/linux/bpf.h` explicitly clears its destination on negative
status. A typed compiled load also returns zero but exposes no fault status.
These three operations need separate value/status semantics even when they
share exception-table recovery. Initializing a copy buffer does not establish
its failure value; status must govern how the result is used.

Raw for both runs is retained at
`results/px3-nested-pagefault-scopes-20261010-01/` and `...-02/`.
The README analyzes both, and its neighboring CSV retains the failed checks,
corrected native statuses and compiled measurements. Run 02's compressed
build log contains the actual native-copy and module disassembly.

Requiring the raw MOV initializer rule produces false failures for this source API. Hard-coding the observed value 1 would instead invent a portable failure contract. Status-led success-data checks repair this fixture at modest oracle/disassembly effort; sources that observe failed destinations additionally require the exact source writes, as the [prefix control](kernel-nofault-copy-prefix.md) demonstrates. Preserving those distinctions fits [Design P4](../../docs/design.md), keeps stock checking unchanged and establishes no copy performance gain.

## Decision and rule location

The [native probe](../experiments/proto/archive/native-abi/nested-pagefault-scopes/probe.c) owns the corrected control's status/data oracle. [Linux maccess](../../kernel/mm/maccess.c) and [the BPF helper](../../kernel/include/linux/bpf.h) define different source effects. [Design P4/Measurement](../../docs/design.md) and [CONTRIBUTING.md](../../CONTRIBUTING.md) own faithful comparisons and retained failures. No product substitution was added.

## Notice it early

Give each compared operation its own status, value and destination-write contract. Keep native disassembly for the actual failing image, and validate fault cases as well as successful reads. Reused oracle assumptions need evidence from the new operation.

Inspect the asm-goto output's uses on every recovery edge before relaxing an
incoming-register requirement. A PHI can carry that result to an observable
store. [Fault-store controls](../../tools/componentizer/plan/test_asm_fault_store.py)
retain direct and PHI fault stores at 16/32/64 bits even when the destination
has an initializer; the existing tied-input control still lifts.

## Related lessons

[Page-fault inheritance](pagefault-disable-inheritance.md), [copy prefixes](kernel-nofault-copy-prefix.md), [fault status and stores](fault-status-store-effects.md), [exception-table types](exception-table-types.md).
