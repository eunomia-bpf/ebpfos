# A live kernel-accounting improvement with an application-level benefit

Raw: `results/ev-eval-20261016-02/`. This workstream applies PX2's already checked
64-round division recognizer to the actual retained `cputime_adjust`
component, preserves its whole module and metadata, then emits BPF with
llc 18.1.3. [The C++ transformation](optimize.cpp) takes the function as an
argument; it has no Linux-name selection rule. It performs no bytecode edit,
relocation, source-call fixture or contract substitution.

The change adds a normal unsigned division when the original high word is
zero and the divisor is nonzero. Every other input retains the complete
original restoring loop. Loads, locks, monotonicity handling, stores and
source NULL checks stay intact. The existing recognizer checks the precise
quotient/remainder recurrences, 64-round bound, lack of loop effects and sole
live result before adding the guard. The broad input differential evidence
belongs to [PX2's earlier study](../../../archive/experiments/proto/archive/performance/sched-cputime-body-cost/README.md);
this evaluation tests the resulting component at its real Linux entry.

Both versions load, preserve the two source writer rows and retain BTF export
ordinal 26, then switch live alongside 184 other bindings. Actual JIT size
changes **614→654 bytes**; proof work **7,933→10,245**, with every check and
budget unchanged. [Loaded sizes](accounting-code.csv), [normal load outcomes](accounting-loads.csv).
This is a compiler improvement to a kernel component, not a scheduler-policy
change or a new admission count.

Ordinary `getrusage` calls exercise the component. The complete-counter arm
records **400,944 real calls per compiled version** in fixed workloads. Three
independent compiled guests, each alternating versions with the identical
workload, reduce the 100,000-call accounting benchmark's median time by
**26.1%, 31.6% and 20.2%**, respectively. Native Linux is run separately for
each pair. [All effects including other workloads](accounting-benefit.csv),
[native-relative costs](../overhead/guest-ratios.csv). All outputs, worker
checksums and accounting monotonicity checks pass during the live evolution.

Two further guests load **identical unchanged code** in both resident
positions. Their accounting-time changes are **-1.8% and +3.8%**, versus
-20.2% to -31.6% for the arithmetic change. The loaded root is 614 bytes in
both control copies. This control addresses the observed risk that code
placement masquerades as an optimization. It does not eliminate every
shared-host or state-history effect. There are only three independent
treatment guests and four samples per version, so this is bounded evidence
for the targeted workload, not a universal speedup or confidence bound.

BusyBox timing does not improve consistently. The source-call sampling
[follow-up](../overhead/sampling-analysis.md) also exposes why the first
2,048-call prefix cannot represent later arithmetic paths. A scheduler-policy
benefit, fairness objective and per-process policy isolation remain separate
experiments. The result here is concrete: an agent applies a semantics-
preserving compiler improvement to a real kernel component, verifies it,
switches it in live and measures lower application-level cost.

RT/U handoff: the exact emitted optimized ELF, unchanged field table and
normal manifest are retained under `results/ev-eval-20261016-02/candidate/`.
They use execution image SHA256
`426ca19061849c6920ab722efc7dc08193ee01c95f1d8460053667c3d5ddc05f`;
recompile/rebind normally for another image. `arithmetic-inputs.tar.gz` keeps
the source component, both variants and recognizer source. Integrating the
generic arithmetic guard into the product compiler belongs to U; no caller
adapter, added native primitive or verifier relaxation is needed here.

The final C++ wrapper reproduces the exact previously executed optimized ELF
byte for byte in a host replay: [reproduction extract](accounting-reproduction.csv).
This confirms the committed wrapper matches the measured artifact; it adds no
KVM execution credit. `executed-tools.tar.gz` retains the actual controllers,
BPF diagnostics, benchmarks and manifests before owned scratch is removed.
