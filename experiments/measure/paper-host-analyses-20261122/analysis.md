# Prompt item 9: retained host analyses

Three host readers have completed without a guest or build:

- [Added denominator definitions](added-definitions/analysis.md): project-origin1,670/1,659/1,617/1,647; each includes472 syscall resolver stubs. Published denominators remain unchanged.
- [Kernel git-history body changes](kernel-changes/analysis.md):250 files changed between v7.1.8 and c6426300d8;60 files (55 .c,5 headers) contain329 existing file/function pairs whose lexical bodies change. This is a source inventory with explicit parser limits, not a semantic or configured-image proof.
- [Isolation live outcome classes beside network](live-failures/analysis.md): isolation29,094 positive,1 observed -524 load error,2,597 missing evidence (1,988 same-image receipts,609 publication records). Runtime/AOT copies are reported separately.

The [2,547-entry census1802 remainder](../../verifier/census1802-trusted-remainder-20261122/analysis.md) was already published by05812a534f:133 load-error/no-terminal-diagnostic,354 explicit budget,2,039 worker-ended incomplete,21 truncated logs,other0.

The [static disassembly reader](disassembly/analysis.md)1961 has now completed on the restored image:143,558 direct and6,179 indirect call sites, with selected ordinary direct paths and the expected syscall task-table site retained. It reads inputs/aot.vmlinux only after raw/04-isolation-restored.marker. It reports direct/indirect sites and all indirect-call callers for inspection, without assuming every indirect call is syscall dispatch or treating a sample as a universal proof. Its compressed full transcript belongs in the persistent raw directory. The read happened after the restoration marker, without booting or building. Real-application and isolation jobs keep their existing priorities.
