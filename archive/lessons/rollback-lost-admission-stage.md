# Rollback did not retain which package admission stage failed

The package loader could close every candidate descriptor and preserve errno after refusing publication, yet leave no record of which check failed. Correct cleanup and useful failure attribution are separate requirements; the same errno can arise at several stages.

## What happened

On 2026-09-21 [1e761940](https://github.com/eunomia-bpf/ebpfos/commit/1e761940a90f9e8f4c2a682bb37e6ace407247fa) added `admission_stage` and `admission_errno` to the prepared set. Four pre-publication checks were identified separately from publication. The failure path saved the stage and error, discarded candidate resources, then wrote the diagnostic fields back and restored errno. Success recorded COMPLETE. The old path already saved/restored errno; the missing information was the failing stage, not evidence that every failure code had been lost.

The [whole committed host fixture](https://github.com/eunomia-bpf/ebpfos/blob/1e761940a90f9e8f4c2a682bb37e6ace407247fa/tests/elf-program-set/test.c) uses three `/dev/null` descriptors and injected callbacks. Its five refusal cases leave the simulated visible epoch at 7, close all three descriptors, and now require the matching stage and errno. A successful callback advances the simulated epoch to 8 and records COMPLETE. This tests host resource/error handling; it does not load BPF or establish real kernel publication. No fresh execution or KVM run is named by this patch.

## Root cause

The old operation reported failure through errno while cleanup reduced its prepared set to empty, without retaining the failed check's identity. Inference: diagnosing or retrying solely from the empty set and a shared error code could assign the wrong stage. The retained patch does not report an actual wrong retry or mixed published epoch. [Source repair](https://github.com/eunomia-bpf/ebpfos/commit/1e761940a90f9e8f4c2a682bb37e6ace407247fa).

## Options and trade-offs

Returning errno alone keeps the API small but is insufficient when checks share a code. Keeping candidate FDs open merely for diagnostics wastes resources and undermines abort cleanup. Retaining a small stage/error record after closing only candidate-owned resources costs modest loader work and keeps recovery tied to what failed. Recording a long provenance or identity inventory would not resolve this observed omission. These diagnostics do not change Linux effects, stock verifier rules or measured runtime performance. [Injected controls](https://github.com/eunomia-bpf/ebpfos/blob/1e761940a90f9e8f4c2a682bb37e6ace407247fa/tests/elf-program-set/test.c).

The historical contract/capability/schema/migration callback API is retired. Today's [compiled runtime and Safety](../../docs/design.md) must finish the real pre-publication obligations, preserve the live epoch on abort and report the actual failure. That needs compiled closure, synchronization and migration work beyond a host stage enum; the diagnostic record is not a new admission gate.

## Decision and rule location

The old loader retained stage/error after resource rollback. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest failure reporting and [Design Safety](../../docs/design.md) owns failure-before-commit rollback. **Open:** full compiled switching and its real failure paths; simulated epochs and FDs do not close that obligation.

## Notice it early

Inject the same errno at different pre-publication checks and verify that the diagnostic still distinguishes them after cleanup. Observe owned resources and the actual visible epoch separately from the report. A failure after an epoch commits needs its own recovery state, as in the [resume-failure lesson](publication-success-resume-failure.md); a stage field cannot promise rollback of completed effects.

## Related lessons

[Complete package preparation](graph-publication-atomicity.md), [original verifier load error](px2-verifier-log-capacity.md), [publication followed by resume failure](publication-success-resume-failure.md).

## Offered update refusal versus resident eligibility, October 16

The [RT cold-refusal repair/CSVs](../../experiments/rt-live/cold-resident-analysis.md) reproduces a later selection error in real four-vCPU KVM. Both immutable graphs load, but reordering complete definitions changes one export's BTF ordinal2→63 without changing any emitted function body. The one-ordinal pair interface refuses `-95`; the old controller drops an independently eligible resident and leaves266 linked. Retrying that resident through unchanged cold entry/ABI checks retains267 while recording the offered refusal separately. A missing-first-export control still refuses `-2` after retry, and normal/forced-failure arms restore all267. Load outcome, offered cold outcome and selected resident outcome are distinct stages; a successful resident retry must not erase the offered failure or mark its artifact current. This adds only cold selection/reporting work, no call-path operation or timing claim. The interface's separate-export resolution and full suspended-stack retirement remain open.
