# Empty assembly was counted as an unmapped machine instruction

A preflight that treats every InlineAsm node as executable x86 can stop valid functions before compilation. An empty template can carry compiler ordering constraints without naming a machine opcode.

## What happened

On 2026-10-02 [842669bf](https://github.com/eunomia-bpf/ebpfos/commit/842669bf) corrected BusyBox preflight and [ded88c14](https://github.com/eunomia-bpf/ebpfos/commit/ded88c14) corrected the global census. The [whole-kernel baseline record](../history/toolchain-before-end-state/whole-kernel/global-baseline.md) reports 49 vmlinux closures incorrectly excluded by empty templates. Recompiling those rows with the original pass revision and matching image emitted seven objects and admitted two in KVM; one new object timed out. The corrected total became 10,334 compiled/3,181 admitted out of 50,585 definitions, replacing only those 49 rows. Raw: `results/m2-global-empty-asm-20261002/`. These were synthetic-entry loads, not Linux execution.

## Root cause

The record identifies a preflight classification error. Inference: an IR operation's assembly container was mistaken for evidence of a target instruction, while its compiler barrier semantics were a separate obligation.

## Options and trade-offs

Blocking all InlineAsm is cheap but loses valid candidates. Dropping every empty node can lose its constraints or ordering. Classifying the actual template and preserving the source's compiler semantics costs small IR analysis, without changing verifier checks or source memory. Replacing only the affected rows on frozen inputs repairs the observed census; unrelated new passes require separate measurements. This fits [Design P1/P4/P9](../../docs/design.md) and establishes no performance gain.

## Decision and rule location

The detector and published baseline were corrected. [Design Compilation](../../docs/design.md) distinguishes instruction lifting from kernel/compiler conventions; [CONTRIBUTING.md](../../CONTRIBUTING.md) requires honest failures. The specific false preflight was repaired.

## Notice it early

Include empty templates with and without side effects/clobbers in preflight controls. Confirm that a reported opcode actually exists and separate preflight refusal from backend or stock verifier rejection.
