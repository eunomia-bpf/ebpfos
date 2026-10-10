# An x86 release flag did not complete preceding non-temporal stores

Store kind matters to completion ordering. An ordinary-store publication
control does not establish that a flag makes earlier streaming stores visible.

On 2026-10-10 PX3 ran the
[native non-temporal completion prototype](../../experiments/proto/non-temporal-completion/README.md)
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

In the image revision's x86 headers, `smp_wmb()` is compiler ordering and
store-release is a compiler barrier plus an ordinary store. `wmb()` emits
SFENCE. The saved native disassembly retains MOVNTI and the SFENCE branch
before publication only in the fenced variant; the common cleanup fence
runs after the reader's consumption acknowledgment. Thus the cleanup did not
silently provide the ordering being tested. Intel documents weak ordering
for streaming stores and fencing of their publication.
[Primary instruction reference](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2b-manual.pdf).

The [previous x86 message control](x86-message-publication-controls.md) could
not distinguish its ordinary-store ordering variants. These streaming-store
outcomes make the hardware-fence distinction visible. A compiler lowering
must preserve the source's machine store and fence effects; substituting a
compiler-only barrier for the source's SFENCE loses the tested completion
ordering. This supplies no universal fence lowering, verifier admission,
minimum shootdown barrier or reclamation proof. No BPF verifier/JIT ran and
no product path changed. [Design P4/P8](../design.md) owns those semantics.

Raw: `results/px3-non-temporal-completion-20261010-01/`; its linked README and
adjacent [91-row CSV](../../experiments/proto/non-temporal-completion/measurements.csv)
include the host archive failure and exact shutdown-notice recovery, alongside
all batches and initial stale samples. The original console remains unchanged
and the reconstructed gzip checksum passes. The guest finished successfully;
recovery is analysis of that run, not a new execution. Linux was existing
native #63, module GCC 13.3.0. [AGENTS.md](../../AGENTS.md) owns execution evidence.
