# Moving INVLPG before stores lost the tested completion ordering

An invalidation instruction has effects at its source position. Retaining
the opcode and a fresh mapping does not preserve the ordering of later stores.

On 2026-10-10 PX3's
[native INVLPG ordering prototype](../../experiments/proto/invlpg-completion-order/README.md)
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

The native disassembly preserves the actual order. The MOVNTI→INVLPG branch
bypasses the explicit pre-publication SFENCE, while the reversed branch puts
INVLPG before its MOVNTI loop. Common SFENCE and cleanup invalidation occur
only after the reader has captured its complete observation. No call, clock
or locked operation silently drains stores in the tested writer sequence.
Later alias probes occur after consumption, rather than at flag observation;
100 fresh probes in the uninvalidation control have an unestablished cause.

Intel documents INVLPG among serializing instructions. AMD's older Family
10h/12h guide also identifies it as a write-combining completion event.
These descriptions help explain why instruction placement matters; they do
not turn this EPYC/KVM control into proof for every machine or hypervisor.
[Intel SDM](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-3a-part-1-manual.pdf),
[AMD guide, Table 11](https://www.amd.com/content/dam/amd/en/documents/archived-tech-docs/software-optimization-guides/40546.pdf).

The compiler must preserve the source's instruction-ordering effects along
with its translation effect. Moving INVLPG earlier can leave a later
completion flag ahead of old-object writes even when the new mapping is
effective. Inserting SFENCE everywhere or deleting source fences on the basis
of this clean branch would need an additional semantic argument; neither is
a product change here. [Design P4/P8](../design.md) owns faithful KOperations.
This extends [remote completion](remote-tlb-request-completion.md) and
[streaming-store publication](non-temporal-stores-before-completion.md).

Raw: `results/px3-invlpg-completion-order-20261010-01/`; the linked README and
adjacent [68-row CSV](../../experiments/proto/invlpg-completion-order/measurements.csv)
retain every batch, first stale samples, mapping/CPU metadata, successful
exit and the clock-watchdog timeout. Original compressed archives remain;
their checksum passes. Native GCC 13.3.0/Linux #63 executed no BPF verifier,
JIT or compiled component. No freed-page reuse, generic minimum fence,
multi-target completion or reclamation proof follows. [AGENTS.md](../../AGENTS.md)
owns evidence; batch durations include coordination and scheduling.
