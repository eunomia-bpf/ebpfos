# Moving INVLPG before stores lost the tested completion ordering

An invalidation instruction has effects at its source position. Retaining
the opcode and a fresh mapping does not preserve the ordering of later stores.

## What happened

On 2026-10-10 PX3's
[native INVLPG ordering prototype](../../experiments/proto/archive/native-abi/invlpg-completion-order/analysis.md)
ran 75,000 trials on four KVM vCPUs. CPU 0 changed an owned virtual alias
from allocated page A to allocated page B. CPU 1 had warmed A, received the
shared request, wrote eight separate cache lines through A's retained direct
alias, and release-published completion. CPU 2 acquire-loaded completion and
read A; CPU 3 generated concurrent atomic traffic. No SMP callback API ran.

MOVNTI followed by INVLPG before publication had zero stale trials in 15,000.
INVLPG followed by MOVNTI had 14,943 stale trials / 119,353 zero words in
15,000, although all later alias probes followed B. MOVNTI without a tested
invalidation had 14,941 / 118,733; ordinary stores plus INVLPG and MOVNTI
plus SFENCE plus INVLPG each had zero. Every nonzero word matched its
generation. Both pages stayed allocated and all cleanup/context checks passed.

[e673d4a1](https://github.com/eunomia-bpf/ebpfos/commit/e673d4a1) publishes the control and extract. It used native Linux 7.1.8 #63 on AMD EPYC 7R12 KVM, four vCPUs and 512 MiB, GCC 13.3.0/GNU ld 2.42. The full run contains 600,000 word observations; no BPF compiler or verifier ran. [Setup and complete mode counts](../../experiments/proto/archive/native-abi/invlpg-completion-order/analysis.md).

## Root cause

The native disassembly preserves the actual order. The MOVNTI→INVLPG branch
bypasses the explicit pre-publication SFENCE, while the reversed branch puts
INVLPG before its MOVNTI loop. Common SFENCE and cleanup invalidation occur
only after the reader has captured its complete observation. No call, clock
or locked operation silently drains stores in the tested writer sequence.
Later alias probes occur after consumption, rather than at flag observation;
100 fresh probes in the uninvalidation control have an unestablished cause.

The report cites vendor manuals for architectural context. Its observed ordering
remains an EPYC/KVM control, not proof for every machine or hypervisor.
[Intel SDM](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-3a-part-1-manual.pdf),
[AMD guide, Table 11](https://www.amd.com/content/dam/amd/en/documents/archived-tech-docs/software-optimization-guides/40546.pdf).

## Options and trade-offs

Moving invalidation earlier can preserve a later mapping probe while losing the tested old-page store ordering, as the reversed control shows. Preserving the source instruction position and memory effects costs faithful lifting/ordering analysis rather than a new runtime check. Adding SFENCE before publication is a measured clean control here but adds a machine operation and does not establish a generic minimal protocol; deleting source fences based on this result is equally unjustified. Ordinary and streaming stores also differ. No isolated instruction cost, stock admission or WK gain was measured. [Sequences and limits](../../experiments/proto/archive/native-abi/invlpg-completion-order/analysis.md), [design P4/P8](../../docs/design.md).

## Decision and rule location

The compiler must preserve the source's instruction-ordering effects along
with its translation effect. Moving INVLPG earlier can leave a later
completion flag ahead of old-object writes even when the new mapping is
effective. Inserting SFENCE everywhere or deleting source fences on the basis
of this clean branch would need an additional semantic argument; neither is
a product change here. [Design P4/P8](../../docs/design.md) owns faithful KOperations.
This extends [remote completion](remote-tlb-request-completion.md) and
[streaming-store publication](non-temporal-stores-before-completion.md).

Raw: `results/px3-invlpg-completion-order-20261010-01/`; the linked README and
adjacent [68-row CSV](../../experiments/proto/archive/native-abi/invlpg-completion-order/measurements.csv)
retain every batch, first stale samples, mapping/CPU metadata, successful
exit and the clock-watchdog timeout. Original compressed archives remain;
their checksum passes. Native GCC 13.3.0/Linux #63 executed no BPF verifier,
JIT or compiled component. No freed-page reuse, generic minimum fence,
multi-target completion or reclamation proof follows. [CONTRIBUTING.md](../../CONTRIBUTING.md)
owns evidence; batch durations include coordination and scheduling.

## Notice it early

Inspect emitted store kind, invalidation position and completion publication as one source sequence. Keep reader-time snapshots separate from later translation probes and cleanup fences. Test a deliberately reversed order alongside source-order controls, preserving original diagnostics; the reversed case exposed 14,943 stale trials here even though all later probes followed B. [Recorded observations](../../experiments/proto/archive/native-abi/invlpg-completion-order/analysis.md).

## Related lessons

[Streaming-store completion](non-temporal-stores-before-completion.md), [collecting remote completions](collecting-completion-versus-remote-store-order.md), [remote request completion](remote-tlb-request-completion.md), [PTE fences and translations](pte-fence-versus-tlb-invalidation.md).
