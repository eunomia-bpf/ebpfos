# Pure subtraction loops — one core body

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Guarded unsigned subtraction and coupled constant increments become quotient/remainder arithmetic | **1 new WK admission and closure-complete body:** `tk_xtime_add` in completed `073245Z`, previously infinite-loop rejection. [Completed verdict/CSV](wk-073245-effects-20261010.md). Scoped baseline rejects `infinite loop detected at insn 38` (45 processed); integrated rule admits the independently checked global (75 processed, unchanged million-instruction limit). Two loops; body 57 → 54 instructions. | **256/256** actual canonical-body outputs match unchanged native IR in a separate four-vCPU guest: complete **640-byte** state, input unchanged. |

WK's later [single-plugin timing comparison](../../archive/history/wk-runs/wk-20261010T103220Z.md)
deliberately replaces the loop plugin with its prior artifact. `tk_xtime_add`
then rejects `infinite loop detected at insn 35`, losing its closure. The
[two-row artifact check](wk-loop-plugin-replay-20261010.csv) confirms that
LLVM 18 accepts `ebpfos-subtraction-loops` from the admitted-run plugin
(`fcdfd7aa…`) but reports `unknown function pass` for the replacement
(`87d2925b…`). Current source still invokes the subtraction summary.
This diagnoses the replay's loss; it does not repair or claim admission for
that deliberately older artifact. No compiler change or new KVM run occurred.

WK's completed [frozen-input replay `155611Z`](../../archive/history/wk-runs/wk-20261010T155611Z-delta.md)
reproduces that loss at instruction 35. Direct SHA-256 readback of saved
plugins matches the two already checked artifacts: canonical `132432Z`
uses `fcdfd7aa…`; the diagnostic replay uses `87d2925b…`. The five-row CSV
also records that active current-source `162136Z` restores `fcdfd7aa…`;
its verdict is pending, not claimed admitted. No registration test was rerun.
The replay takes 25.34 minutes, has six admission gains and one loss, and
changes a plugin containing two passes. It does not establish a new U gain
or a regression in the current rule.

The generic C++ rule is in `subtraction_loops.h`, called by the existing
finite-effect pass; WK's recipe requires no change. It selects only pure
single-block loops with an entry proof `x >= divisor` and recurrence
`x -= divisor`. Final remainder is `x % divisor`; coupled increments use
`initial + (x / divisor) * step`, with ordinary modular arithmetic. No
iteration cap, fallback, memory representation or verifier change.

Zero divisors require a source-provided `mustprogress` promise (infinite
pure iteration is then undefined), or a proved nonzero divisor. Selected
SSA inputs are frozen at their definition so an `undef` choice cannot differ
between the existing guard and division. Observable iteration effects and
escaping intermediate values exclude the loop. Four negative shapes remain
LLVM-identical; 4,096 defined host arithmetic outputs match. The existing
finite-effect/untouched-pointer-loop regression test passes.

Execution uses an instrumented static-call wrapper around the actual body
and private original-layout state; the separate admission test checks the
global body independently. Shifts 0/6/12/18/24 and zero-to-multiple carries
are tested, not arbitrary invalid clock state. This is no concurrency,
performance, per-CPU memory-model or whole-kernel execution claim.

LLVM 18.1.3; canonical `2d3e88d9f` guest/BTF read in place. Execution uses
existing L1 image #32 (`fefd5968…`), unchanged stock verifier. Prepared source
SHA `f50693df382e2e0d73fb017d89cdb64cc1bda94242e13ee36c97c153d5e1b4dd`.
Raw: `results/u-subtraction-loops-20261010/`, compressed alongside as
`results/u-subtraction-loops-20261010.tar.gz`; [key CSV](subtraction-loops-20261010.csv).
It retains commands, exact pass/object identities, scoped source, serial and
verifier logs, outputs and failed setup attempts. Full inputs/images are not
copied. An initial 8-MB verbose log saturated; statistics-only logging
admitted the same wrapper. A subsequent parser read that earlier archive
by mistake; corrected postprocessing reuses completed native/statistics
observations. The final guarded implementation emits byte-identical objects
to the integrated KVM-tested body and wrapper. No independent whole-image
round was launched. [Diagnostic wrappers](../../tests/subtraction-loops/run.py).
