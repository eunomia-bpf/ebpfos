# A faulting repeated copy advanced both pointers and identified one access

A copy fault reports more than failure: completed destination words, coupled
source/destination progress and the actual failing read or write matter.

## What happened

On 2026-10-10, [8f294fe0](https://github.com/eunomia-bpf/ebpfos/commit/8f294fe035079a57a1e3a5fd234c6de777c9b279)
published these native observations and the adjacent CSV.
The [REP copy prototype](../../experiments/proto/archive/native-abi/rep-movs-fault-side/analysis.md)
ran 512 native cases / 256 hard timers in real four-vCPU KVM. Its 192 partial
cases retained two copied words and RCX=2; RSI and RDI both advanced 16 bytes
forward or backward, even when only one range reached an unmapped guard.
All page-fault frames and recovered registers agreed. All source words and
other destination words stayed intact. Sixty-four zero-count calls with both
pointers unmapped neither faulted nor copied.

All 128 cases with both sides invalid at the next iteration reported a
source-read fault. The guest measured this choice without requiring it in
its verdict. The whole run recorded 256 source-read faults (hardware code 0)
and 128 destination-write faults (code 2), with zero context/memory/register
errors. The [516-row CSV](../../experiments/proto/archive/native-abi/rep-movs-fault-side/measurements.csv)
and analysis cite `results/px3-rep-movs-fault-side-20261010-01/`, whose original
complete archive passes its gzip checksum. GCC 13.3.0 and Linux
`7.1.8-00269-gb809cfaaf37b-dirty #63` supplied this native behavior on an AMD
EPYC 7R12 guest. No BPF admission or compiled BPF entry ran.

## Root cause

Completed iterations consume one source and destination word together; the
faulting iteration leaves both pointers at its current operands and RCX at
its remaining count. The
[Intel REP description](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2b-manual.pdf#page=553)
explains interruption progress and count-controlled execution. The
[stock default fixup](https://github.com/eunomia-bpf/ebpfos-linux/blob/b809cfaaf37b/arch/x86/mm/extable.c#L33)
redirects IP without resetting these registers for this entry type.
The source-first fault choice is an observation of this AMD/KVM setup,
not a processor-independent priority claim derived from that reference.

## Options and trade-offs

A single failure bit loses which authority failed and the paired progress.
Resetting one pointer without the other changes the next word pair. Checking
both complete ranges before any copy would suppress the observed prefix.
Returning actual pointers/count/status and preserving the instruction's
fault convention costs compiler/result-lowering work. Splitting or reordering
read/write effects needs its own source-equivalence evidence; swapping the
fault choice would differ from these measurements. None of these choices
permits unchecked pointer ranges or weakened stock verification. No product
implementation or performance gain was measured.

## Decision and rule location

The prototype stays under experiments. [Design Compilation and KOperations](../../docs/design.md)
owns source fidelity; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns execution evidence.
The existing word-to-byte bound, pointer proof and exception-type obligations
remain in force. This result supplies real read/write fault observations,
not a new verifier rule or completed kernel compiler lowering.

## Notice it early

Separate source-only, destination-only and both-invalid controls, after a
completed prefix and before the first word. Record the actual fault address
and hardware read/write code separately from software status. Check both
progress registers and the memory snapshot. Do not infer absence of source
reads or destination address checks from final memory alone. Remapping and
resumption, overlap, MCE, MMIO and other processors remain untested.

## Related lessons

[REP store register progress](rep-fault-register-progress.md),
[word count versus byte footprint](rep-word-count-versus-byte-footprint.md),
[exception types](exception-table-types.md),
[nofault store prefix effects](nofault-store-prefix-effects.md).
