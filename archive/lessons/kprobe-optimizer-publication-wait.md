# A diagnostic probe's optimization wait can hold publication

The [reference prototype](../../experiments/proto/archive/runtime/entry-object-reference/analysis.md)
paused a task while another CPU changed Linux static calls. Its first
publication hit the test pause timeout in two native runs: ten seconds in
`results/proto-entry-object-reference-20261011-04/` and sixty seconds in
`results/proto-entry-object-reference-20261011-05/`. Each then completed 127
calls with one expected closed-gate refusal after the pause expired. IRQs
were enabled, so that condition alone did not make publication progress.

Kernel `kprobe_optimizer` holds the instruction-patching mutex while calling
`synchronize_rcu_tasks`. The static-call publisher needs that mutex, and the
paused task has not reached a quiescent point. This explains the observed
wait as an observer/publication dependency; it is an inference from source
and the controls, because no blocked-task stack was captured.

The prototype disables probe optimization through the stock guest sysctl
before registering its three observers. Native runs `-06`, `-07` and `-08`
then complete all 128 calls without timeouts; final `-08` also matches stock
JIT execution and every lifetime observation. The raw sysctl readback is zero.
This changes the diagnostic probes, not verifier semantics, budgets or kernel
code. [Attempt counts](../../experiments/proto/archive/runtime/entry-object-reference/attempts.csv).

An observer can add its own grace-period and instruction-patching dependency.
Disabling its optional optimization costs probe overhead but removes that
background publication path in this setup; no latency claim was measured.
Increasing a timeout did not repair the dependency. This establishes no
production switching protocol or arbitrary-race proof. Rules remain in
[CONTRIBUTING.md](../../CONTRIBUTING.md) and [Design Safety](../../docs/design.md).
