# Complete native context slots

Question: does the retained `program_context` rejection require a new verifier
rule, or did the producer lose the native context slot's pointer type?

The saved `FSE_buildDTable_wksp` object rebuilt a native pointer from byte loads;
the verifier reported `size 1 must be 8`. MEASURE's handoff retains that cause
and identifies the frozen recipe. Production compiler commit `6432e5b2fc`
preserves alignment for complete pointer or integer context slots. It changes
no executable IR instruction and leaves ordinary buffer loads unchanged.

The setup and exact image identity are in [config.json](config.json). Focused
LLVM units check alignment, instruction identity, idempotence, and exclusions.
The paired KVM test uses the same prepared kernel for both producers, observing
`vfs_getattr` arguments and native values. It does not execute the saved Linux
body. Raw evidence is under `results/u-x4-context-slots/`.

| Focused check | Result |
| --- | --- |
| Earlier packed producer | Pointer-slot loads rejected |
| Complete aligned slots and repaired producer | Load and execute; native pointer and scalar observations match |
| Narrow loads, invalid offsets and incompatible contexts | Rejected without execution |
| Callable entries and ordinary buffers | Compiler leaves their alignment unchanged |
| Compiler units and final full `make test` | Pass |

The initial fixture improperly read a spilled pointer in pieces and rejected;
the final fixture preserves whole pointer words. An earlier stopped full suite
has no verdict; `make-test-final-exit.json` records the successful complete run.

Conclusion: this supplied cause belongs to compiler emission, and the generic
production fix already has focused unit and KVM evidence. Retain the verifier's
full-width pointer-slot check. No residual verifier cause, whole-image gain, or
X4 completion follows from these focused tests. MEASURE owns the current
compiler measurement; WK owns packaging. U moves to the released BTF argument
class without waiting for another measurement.
