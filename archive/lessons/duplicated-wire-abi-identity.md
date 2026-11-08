# A copied ABI constant drifted from its wire header

Package generation and the kernel can use the same named contract while embedding different bytes. A copied constant can reject a valid package before the underlying operation runs.

## What happened

The 2026-08-21 [adapter-seal result](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/docs/tmp/provider-split-20260818/split-adapter-seal-result.md) records an EKEYREJECTED bootstrap: admission.c retained the old native contract digest after its public constant changed. Kernel `083ea5e` and parent [9243557a](https://github.com/eunomia-bpf/ebpfos/commit/9243557a) repaired parity. Raw `results/split-adapter-seal-preflight-20260821a/` and subsequent preflights preserve the failed path. This is evidence of a duplicated definition, not justification for restoring the retired signature machinery.

The same day, [53a2ce98](https://github.com/eunomia-bpf/ebpfos/commit/53a2ce98) changed the KOperation test’s copied ioctl magic from 0xeb to the actual eBPFOS value 0xe7. This inspected one-line correction establishes a mismatched consumer constant, not a claimed ioctl collision or a new KVM result. The 2026-06-13 [attach/artifact review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-13-phase1-validation-and-artifact-gates-implementation.md) had already identified the absence of a shared UAPI layout/header check; it checked real field offsets as well as size.

The 2026-10-24 integer-result diagnostic used bare commands 0/1/2; command 2 reached Linux FIGETBSZ and overwrote the first input word with 4096 before the device method ran. The native arm failed first (`results/p-record-result-20261024/native-diagnostic/`). Its shared caller now derives private commands with `_IOWR`, and the device checks their type and size. The same diagnostic also needs volatile function targets so Linux LTO preserves actual native calls rather than inlining the result bodies.

The October 28 P stack-argument fixture repeated bare commands 0/1/2. FIGETBSZ handled command 2 before the module, leaving its returned tier unset. Runs `results/p-c4/stack-trusted-v3/` through `stack-trusted-v5/` preserve the failure; `stack-trusted-v6/` uses a private command range and passes. The fixture now shares its command and request definitions in `stack_types.h`.

The 2026-10-27 RT timekeeping diagnostic repeated the stock-ioctl collision even with `_IO`: `_IO('T', 0x52)` is 0x5452, Linux FIOASYNC. After 28 correct four-CPU observation rows, the disarm request reached `fs/ioctl.c` before the file operation and its null argument failed `get_user` with EFAULT (`results/rt-timekeeping-bindings-20261027-05/`). The shared header now assigns the private disarm command `_IO('C', 0x7c)`. Both complete public-interface sessions, their separate native boots, and the preserved partial attempt are described in [the analysis and CSVs](../archive/experiments/rt-linking/timekeeping-bindings-20261027/analysis.md). An ioctl encoding macro alone does not reserve a command against stock dispatch. This repair changes only diagnostic control, with no new check in a replacement body.

## Root cause

The same contract bytes were maintained independently in the kernel implementation and wire definition; the report identifies the stale copy.

## Options and trade-offs

Synchronizing copies is a small repair but leaves recurring drift risk. Deriving each consumer from one actual declaration reduces maintenance and preserves the true interface. Additional hashes or signature gates impose build/runtime effort and can repeat obsolete policy without proving Linux behavior. Today’s C++ compiler should retain real ABI types and stock admission; performance was not measured by this repair.

## Decision and rule location

The old admission path was repaired and retired. [AGENTS.md Rule hygiene and Execution evidence](../../AGENTS.md) keeps one rule owner and disallows redundant identity gates; [design P2/P3](../../docs/design.md) owns actual typed exports.

## Notice it early

Change the authoritative ABI definition and build its real consumers. Inspect transmitted bytes and the first raw error instead of assuming a matching label implies matching fields.
