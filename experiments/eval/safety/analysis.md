# Safety: rejection and recovery on the running path

Raw: `results/ev-eval-20261016-01/`, two compiled KVM guests plus their separate
native controls. [All verdicts, recovery and output checks](checks.csv).
Every required check passes and all four controllers report zero errors.

Each compiled guest attempts an evaluation BPF object with a constant scalar
address load. The actual kernel verifier rejects it with
`R1 invalid mem access 'scalar'`, after two processed instructions under the
unchanged 1,000,000-instruction budget. The complete message is retained in
`compiled-{plain,observed}/invalid.verifier.gz`. This tests memory admission;
the invalid object is never published as a replacement.

An actual 184-entry binding request with one invalid compiled-function ID
is rejected before activation and leaves the descriptor inactive. After live
switching, a stale expected-version request returns **-116 (ESTALE)** and
leaves version 2 selected. A deliberately terminated workload is observed as
signaled; the controller invokes the existing recovery operation, restores
all 184 native entry prefixes, then successfully runs another complete
BusyBox workload. Across both compiled guests, **736** entry-byte checks
match the second version or the restored native entries.

All 32 fixed outputs per workload across native/compiled and ordinary/observed
arms match exactly; CPU hotplug readbacks, RR-policy/interval checks and worker
checksums also pass. Neither compiled guest reports a kernel Oops or panic.
These are finite negative controls and application checks. Rollback restores
code bindings; it does not undo source memory effects. Killing a workload is
not faulting an executing kernel replacement. These runs establish neither
state migration, arbitrary fault recovery nor a proof of safe switching across
all suspended frames; old graphs remain subject to RT's existing retention
constraints. The historical 2,048-subprogram image cap remains explicit.

Next experiment: incompatible real replacement signatures and source writer
authority failures through the same loader, followed by partial-publication
failure injection and a stateful application recovery comparison. Preserve
the existing checks and report each failure at the layer actually reached.
