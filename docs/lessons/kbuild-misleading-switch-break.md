# A switch break on an else line stopped the native build

The first [double-shift prototype](../../experiments/proto/double-shift-count-domain/README.md)
failed before guest execution because each multiline if/else ended with
`else DOUBLE(...); break;` at the else indentation. The switch break was
unconditional, but its layout suggested that the else guarded it.

GCC/Kbuild rejected all three operand-width cases with
`-Werror=misleading-indentation`, then make returned 2. Raw
`results/px3-double-shift-count-domain-20261010-01/` retains the exact
source in `initial-probe.c.gz`, complete build log, commands and frozen
build-source archive. The [combined CSV](../../experiments/proto/double-shift-count-domain/measurements.csv)
preserves three build-error rows and the original CalledProcessError.
No kernel module, guest console or execution result came from that attempt.

Separating the break onto its own switch-indented line repaired the layout.
The arithmetic metadata was also completed for zero-count expected carry;
the assembly instructions under test did not change. The corrected source
builds without warnings and executes in real KVM in
`results/px3-double-shift-count-domain-20261010-02/`: 720 calls / 360 timers,
624 defined result/flag comparisons and 96 explicitly undefined observations,
with all source/context checks passing. Both attempts are analyzed by the
same README and adjacent 728-row CSV; compressed raw is retained.

This is a prototype build fact, not an instruction failure or BPF rejection.
Use layout that exposes the actual switch control flow before interpreting
a build result as execution evidence. [AGENTS.md](../../AGENTS.md) owns honest
failure/evidence reporting; no new repository rule or product change is needed.
