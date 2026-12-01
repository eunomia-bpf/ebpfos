# An x86 release flag did not complete preceding non-temporal stores

Store kind matters to completion ordering. An ordinary-store publication
control does not establish that a flag makes earlier streaming stores visible.

## What happened

On 2026-10-10 [011cf398](https://github.com/eunomia-bpf/ebpfos/commit/011cf398bc89db36cf517e5527c068cffd3731b4) publishes the
[native non-temporal completion prototype](../../experiments/proto/archive/native-abi/non-temporal-completion/analysis.md)
in one four-vCPU KVM guest. CPU 0 wrote eight words in separate cache lines,
then release-published a flag. CPU 1 acquire-loaded that flag before reading
the words. Two other CPUs supplied concurrent atomic traffic. Three batches
per variant supplied 30,000 trials each.

Ordinary stores and MOVNTI followed by `wmb()` / SFENCE each had zero stale
trials. MOVNTI followed only by release had 29,972 stale trials and 239,405
zero-word observations; adding `smp_wmb()` had 29,958 / 239,340. Every nonzero
word matched its generation. The reversed publication control produced
30,000 stale trials / 240,000 zero words. All 150,000 trials had zero reported
timeouts, CPU errors or context changes. Every page stayed allocated.

The recorded native Linux is `7.1.8-00269-gb809cfaaf37b-dirty` #63; QEMU 8.2.2 uses four vCPUs/512 MiB, GCC 13.3.0 and GNU ld 2.42. All 1,200,000 word observations are retained. The source and disassembly were read in place, with no canonical input copy. [Identity, commands and measurement extract](../../experiments/proto/archive/native-abi/non-temporal-completion/analysis.md).

## Root cause

In the image revision's x86 headers, `smp_wmb()` is compiler ordering and
store-release is a compiler barrier plus an ordinary store. `wmb()` emits
SFENCE. The saved native disassembly retains MOVNTI and the SFENCE branch
before publication only in the fenced variant; the common cleanup fence
runs after the reader's consumption acknowledgment. Thus the cleanup did not
silently provide the ordering being tested. Intel documents weak ordering
for streaming stores and fencing of their publication.
[Primary instruction reference](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2b-manual.pdf).

## Options and trade-offs

The [previous x86 message control](x86-message-publication-controls.md) could
not distinguish its ordinary-store ordering variants. These streaming-store
outcomes make the hardware-fence distinction visible. A compiler lowering
must preserve the source's machine store and fence effects; substituting a
compiler-only barrier for the source's SFENCE loses the tested completion
ordering. Preserving the actual source store kind and its hardware fence costs lifting/KOperation work and keeps the tested Linux effects. Replacing MOVNTI with ordinary stores might change cache/performance behavior and needs a separate semantic argument; no such transformation was tested. Inserting SFENCE everywhere can impose ordering/cost beyond the source and supplies no measured minimum protocol. No isolated fence cost or stock BPF acceptance was measured; the durations include scheduling/coordination. [Source variants, disassembly and limits](../../experiments/proto/archive/native-abi/non-temporal-completion/analysis.md), [Design P3/P4/P6/P8](../../docs/design.md).

## Decision and rule location

This supplies no universal fence lowering, verifier admission,
minimum shootdown barrier or reclamation proof. No BPF verifier/JIT ran and
no product path changed. [Design P4/P8](../../docs/design.md) owns those semantics.

Raw: `results/px3-non-temporal-completion-20261010-01/`; its linked README and
adjacent [91-row CSV](../../experiments/proto/archive/native-abi/non-temporal-completion/measurements.csv)
include the host archive failure and exact shutdown-notice recovery, alongside
all batches and initial stale samples. The original console remains unchanged
and the reconstructed gzip checksum passes. The guest finished successfully;
recovery is analysis of that run, not a new execution. Linux was existing
native #63, module GCC 13.3.0. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns execution evidence.

## Notice it early

Vary actual instruction/store kind, not just C barrier spelling. Inspect the machine fence position and ensure cleanup drains only after the reader captures its observation. Compare the reversed control and ordinary stores before treating zero stale trials as a general memory-model proof. These are the recorded experiment's controls; no compiled streaming-store rule is established. [Protocol and raw disassembly](../../experiments/proto/archive/native-abi/non-temporal-completion/analysis.md).

## Related lessons

[Ordinary x86 publication](x86-message-publication-controls.md), [LLVM acquire/release selection](llvm18-acquire-release-selection.md), [barrier scratch contention](locked-barrier-scratch-false-sharing.md), [remote completion](remote-tlb-request-completion.md), [interleaved serial records](interleaved-serial-records.md).
