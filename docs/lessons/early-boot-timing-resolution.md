# Early boot clock differences can hide loader work

The KVM bootstrap loader control admitted and executed its component at five
native Linux boot stages. At the four earlier stages, `ktime_get_ns()` gave
zero for both the successful verifier/JIT call and invalid-pointer rejection.
At late init it measured 2,982,258 ns and 35,315 ns respectively.

The console places `clocksource: Switched to clocksource tsc-early` after the
core-stage probe and before the late probe. Earlier boot readings were exact
multiples of 4 ms (88, 112, 372 and 384 ms); the configured tick rate was
250 Hz. Inference: the earlier measurements were below the active clock's
resolution. They do not demonstrate free loading, constant cost or speedup.

Evidence: `results/px3-bootstrap-loader-20261010-02/linux-console.log.gz`,
the saved config and [the prototype](../../experiments/proto/bootstrap-loader-stages/README.md).
The experiment reports these early durations as unresolved and retains their
raw zero readings. Its admission/execution observations do not depend on
those durations. A separately measured virtual-TSC interval could answer the
early cost question, but would still include VM scheduling and would not be
physical core cycles; that follow-up was not run.

The evidence rule remains in [AGENTS.md](../../AGENTS.md). No product timing
gate or verifier policy was added.
