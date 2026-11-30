# A deliberate clear-DF control triggered objtool's redundant-CLD diagnostic

A baseline instruction with no runtime effect can still violate a native
build check's expected machine-state transitions. Keep that diagnostic
separate from both guest outcomes and BPF verification.

## What happened

The [direction-flag interrupt prototype](../../experiments/proto/archive/native-abi/interrupt-direction-flag/analysis.md)
ran three four-vCPU KVM boots on 2026-10-10. Each passed 128 actual timer
interrupts, including 64 set-DF callers whose C callbacks copied forward
and whose interrupted flag was restored afterward.

The first module build warned `worker+0x142: redundant CLD` at an explicit
baseline clear. Removing that instruction shifted the warning in the
second build to `worker+0x155`, at the shared cleanup. The final source
uses separate assembly windows: the set path executes STD then CLD; the
clear path executes neither. Both paths disable IRQs before returning to
C, including when their bounded wait expires. The third build has no
warning, and its KVM observations match the earlier flag/copy outcomes.
Both earlier sources, warnings and observations remain retained.

## Root cause

The image-revision objtool checker tracks a direction-state boolean. STD
sets it and CLD clears it; a CLD reached with that state already clear
inside a function emits the redundant-CLD diagnostic. The shared cleanup
was redundant on the clear path while needed on the set path.
[Image-revision checker](https://github.com/eunomia-bpf/ebpfos-linux/blob/b809cfaaf37b/tools/objtool/check.c).
This source inspection explains the warnings. The first two builds still
produced modules and completed their guest runs; successful loading did
not establish that the native checker accepted every path without warning.

## Options and trade-offs

Ignoring the warnings would retain measured outcomes but leave a noisy
fixture. Unconditionally deleting cleanup would leave the set path invalid
for C. Separate assembly windows make each transition explicit to the
checker while preserving both measured caller modes, at small code
organization cost. Weakening the checker or inserting an annotation that
hides flag behavior is unnecessary and was not done. These are fixture
changes rather than a Linux or BPF compiler repair.

## Decision and rule location

Inspect build diagnostics alongside executed observations; preserve the
actual machine-state transitions when making a control explicit.
[AGENTS.md Execution evidence](../../AGENTS.md) owns honest evidence;
[Design P4/P7/P8](../../docs/design.md) owns faithful machine effects. No product,
kernel or verifier path changed. The prototype parser now extracts the
observed build warnings into its CSV; no admission gate was added.

Raw `results/px3-interrupt-direction-flag-20261010-01/`,
`results/px3-interrupt-direction-flag-20261010-02/` and
`results/px3-interrupt-direction-flag-20261010-03/` remain compressed.
The linked README analyzes them and adjacent [404-row CSV](../../experiments/proto/archive/native-abi/interrupt-direction-flag/measurements.csv)
retains both build warnings, all 384 cases and zero guest exits. First/second
archive recovery preserves original errors and consoles; all analyzed
archives pass their full gzip checksums. The final run needed no recovery.
Native Linux #63, GCC 13.3.0, QEMU 8.2.2; no BPF compiler/verifier/JIT ran.

## Notice it early

Read the module build log before declaring a clean run. Keep clear and set
flag paths explicit, restore the C-required state before leaving assembly,
and compare guest snapshots after any fixture change.

## Related lessons

- [Saved interrupt flags versus active C direction](interrupt-direction-flag-versus-saved-frame.md).
- [Machine flags and atomicity](machine-flags-and-atomicity.md).
