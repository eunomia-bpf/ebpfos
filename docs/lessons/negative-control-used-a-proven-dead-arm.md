# A negative control used a proven-dead select arm

The existing source-effect control selected an oversized memset length with
the same condition that controlled its loop. At the exit block that condition
is false, so only the four-byte length reaches the store. Extending source
range propagation exposed the control's mistaken expectation of an unknown
write. The unchanged pass passed; the extended pass failed local assertion 16.

The control now uses an independent input for the oversized arm and separately
checks the proven-small select. Both pass, together with the complete existing
source-type suite. [Analysis and CSV](../../experiments/sc-static-calls/ALLOCATED-TAILS-20261010.md).
Raw: `results/sc-allocated-tails-20261010.tar.gz`
(`old-tests-new-pass.log`, `baseline-controls.log`, `controls-final.log`).
These are host compiler controls, not execution or admission evidence.

Keep negative paths reachable under the actual source facts. The range rule
in [indirect_calls.h](../../tools/componentizer/static_calls/indirect_calls.h)
retains all feasible PHI inputs and refuses cycle-dependent pruning.
