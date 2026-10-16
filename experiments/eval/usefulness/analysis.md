# Usefulness: live compiler improvement, measured benefit still limited

Raw: `results/ev-eval-20261016-01/`. This first executed experiment compares
ten retained older components with the agent-implemented private-argument
compiler optimization from [RT](../../rt-live/private-arguments-analysis.md).
It removes unused trailing scalar formals from private helpers while retaining
their pointer checks, source reads and public interfaces. The evaluation
reuses those compiler outputs; it does not claim to have invented a new policy
or rerun the original compiler development. [Every live version](versions.csv),
[actual loaded root-code sizes](code.csv), [application timings](../overhead/workloads.csv).

Both versions verify and are switched live together with the other 174
bindings in two KVM guests. BusyBox continues across twelve loaded switches
and all fixed-work outputs match the separate native run. Actual JIT exports
confirm **319 fewer root-code bytes** across ten originals, including
`sd_degenerate` 185→149 bytes, `group_balance_cpu` 106→88 and
`is_mergeable_anon_vma` 501→380. Helpers/callees are excluded from those root
byte totals. Both copies retain the same source field-authority mechanism.

Only `sd_degenerate` is observed among the changed roots with this selected
observer set: 56 recorded calls in each version, **40 ns median in both**.
`group_balance_cpu` is selected but unobserved; the other eight changed roots
are uninstrumented. Their zero sample counts mean timing is unavailable.
Without source observers, old/new BusyBox medians are 559.98/566.82 ms;
RR workers 7.38/7.94 ms; syscall/pipe 9.67/9.77 ms. Four samples per version,
shared-host activity and different loaded code locations do not establish a
causal performance change. A smaller linked implementation is measured;
**a runtime or scheduler-policy benefit is not established**.

This starts the live evolution experiment with an actual agent-produced
change on working code. Next: select a hot observed scheduler component,
make a source-level policy change with a concrete throughput/latency objective,
compile through the existing product path, and alternate old/new/native under
that workload while checking fairness, application output and rollback. A
policy experiment requires an admitted relevant scheduling decision, not just
an empty callback or an interval-reporting function. No policy benefit or
per-process version isolation is claimed here; RT/SCH and PP own those
implementation paths.
