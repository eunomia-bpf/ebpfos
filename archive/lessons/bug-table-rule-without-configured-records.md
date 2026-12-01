# A BUG-table lowering had no records in the configured image

A section-aware lowering can be correct for Linux configurations that emit
BUG records and still apply to none of the current failures. Trap prevalence
alone did not show that the configured image supplied the warning/terminal
metadata the candidate needed.

## What happened

On 2026-10-10, [commit `f30de37a`](https://github.com/eunomia-bpf/ebpfos/commit/f30de37a9bdb30222ab369686e57b6bc9c92e073)
published the configured BUG-record probe. Only WK's 252 first-failure
originals were lowered. Their 503 residual sites included 382 TRAP sites,
with zero associated BUG records: canonical `CONFIG_BUG` was disabled and
the linked ELF had no `__bug_table` section.
[Analysis](../../experiments/p-asm-files/BATCH.md) and
[CSV](../../experiments/p-asm-files/bug-records-20261010.csv) retain those
counts and configuration evidence in `results/p-bug-records-20261010.tar.gz`.

The candidate reader covered configured layouts and relative object/linked
records, retaining warning, once, argument and taint flags. Fifteen reader
controls, 33 refusal controls and 50 report tests passed. Paired source IR
was unchanged after removing diagnostic metadata; the all-120 assembly
overlay was byte-identical. That census remained 34 definitions, 47 aliases,
39 unavailable plus one call-context variant and 79 inline bindings.
LLVM 18.1.3 and matching L1/BTF `7d066656c` are recorded. Candidate product
edits were removed; there was no new stock admission, KVM execution or
whole-image batch. Failed setup and the candidate patch remain retained.

## Root cause

On 2026-10-11 the active WK `020934` table again had bare UD2 as the first
failure in 274 originals, including 22 frozen CORE members. The initial plan
to add a record reader repeated this trap: canonical `CONFIG_BUG` remained
disabled and its ELF still lacked `__bug_table`. No reader was retained.
The small MC diagnostic repair names the required typed invalid-opcode frame
and compiled Linux handler instead of a memory lowering. All 22 paired CORE
units retain structurally identical executable IR, with 31 remaining traps;
three new and nine existing host methods pass. The all-120 body outcomes stay
35 lifted/47 aliases/38 unavailable plus five caller variants. There is no
new execution, compilation or admission gain. [Analysis/CSV](../../experiments/p-asm-files/BATCH.md)
cite `results/p-trap-context-20261011.tar.gz`, including the failed baseline
controls, selected source units, configuration/section output and comparisons.

The candidate needed configured metadata that this image did not emit.
The selected failures established residual trap instructions, not that their
source semantics were described by BUG records. This is distinct from
[confusing warning and terminal flags](warning-versus-terminal-traps.md)
when records do exist. No record is not a proof that a trap returns, exits
or may be replaced with an unrelated instruction.

## Options and trade-offs

Keeping the reader could support another configuration, but adds compiler
maintenance without demonstrated current applicability. Withholding it keeps
the present compiler smaller and the unsolved fault semantics visible.
Checking the actual configuration, sections and selected sites before a
candidate is cheap compared with building a semantic rule and its controls.
Forcing `CONFIG_BUG` on changes the source configuration and does not repair
this image. Treating missing records as permission to emit an exit could
simplify stock control flow while changing Linux's invalid-opcode behavior.
Faithful MC/section handling must retain the actual exception context under
[design P1–P4/P8](../../docs/design.md). No performance comparison was measured.

## Decision and rule location

P withheld the candidate and retained its zero-applicability probe.
[Implementation workstream rules](../history/2026-10-25-implementation-before-organization.md#current-phase-whole-image-batch-failures-fixed-by-cluster)
own expected gain from WK rows; [design Compilation](../../docs/design.md) owns
configured section semantics. Warning/terminal behavior and the remaining
invalid-opcode context are still compiler obligations, not solved by this
host reader. No additional admission gate was added.

## Notice it early

Inspect the image's actual config and ELF sections, then join proposed
records to the real residual sites before predicting a gain. Keep a passing
synthetic metadata reader separate from current image applicability, emitted
IR changes, stock admission and execution.

## Related lessons

- [Warning continuation versus terminal traps](warning-versus-terminal-traps.md).
- [An MC rule without image instruction bindings](mc-rule-without-image-binding.md).
- [Zero-gain probes](zero-gain-probes.md).
- [Exception-table types](exception-table-types.md).
