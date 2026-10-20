# Canonical compiled-callee batch restart

The prior whole-image controller selected native import bindings and measured
runtime substitution. Those mechanisms are removed from the design. Its
controller and four STATUS observers were stopped without deleting their
outputs; [the preceding live status](wk-before-closed-restart-20261020.md)
retains their claims and limitations. No prior result becomes a new admission.
Raw interruption observations: `results/wk-closed-restart-20261020/`.

The existing `run.py` path compiles original bodies with the current C++
passes, retains real global callees/BTF prototypes and compiler-kept static
helpers, loads in KVM, joins M2 labels and derives closure conjunctions.
The report now keeps the largest 20 causes in measured order, with three
examples each. Sixteen compiler workers use all host cores; four four-vCPU,
4-GiB guests avoid the former fourfold CPU oversubscription. No verifier
limit or compiler idiom is changed.

A real control exposed L1 field-authority options sent to the canonical
loader, which returned EOPNOTSUPP before verification. Canonical preparation
now omits those unsupported options; its preparation-cache key also differs
from the L1 route so old authority-bearing logs cannot be restored. L1
analysis and options remain intact. The test harness lacked a pending-state
field and selected an intermediate rather than final lowered unit; both are
repaired. Its old out-of-bounds read examples now use upstream-supported
untrusted probe reads and therefore admit; forbidden scalar-address stores
supply the current negative controls. Failed attempts remain retained.

[Extract](wk-closed-restart-20261020.csv): 137 host checks pass. The final
nine-object KVM boot completes: five objects load, three reject forbidden
writes (including duplicate debug names), and one unresolved external stops
at ELF open. Named callers admit even when their real callee rejects;
closure stays false, and a static root is not credited as an independently
verified global. No entry executes. Raw: `results/wk-closed-controls-20261020/`
(first harness/expectation failures), `results/wk-closed-controls-fixed-20261020/`
(outdated read-negative expectation), and
`results/wk-closed-controls-final-20261020/` (passing controls). Each keeps
compressed logs, inputs and actual KVM triplets. The final identity records
the generated compiler binaries used from `wk-20261020T064313Z`.

**Stock-verifier constraint:** the selected canonical image is custom Linux
`2d3e88d9f` (image `b068d04e3e74`), not upstream v7.1.8. Direct source readback
finds `BPF_MAX_SUBPROGS=2048` versus upstream 256. Existing executable-limit
[readback](wk-subprogram-limit-readback-20261016T0033Z.md) documents the earlier
increase. This restart changes no limit. Canonical verdicts are recorded
as such; they do not establish the requested upstream-stock admission.
No matching image with unchanged upstream limits was found in the existing
canonical/build image roots. Compilation and canonical diagnostics proceed;
the upstream-stock arm remains unmeasured.

The [eight-original diagnostic](wk-20261020T064313Z.md) completed: three
compiled, zero own-body admissions, five CPU/context assembly stops and three
unresolved-helper stops before body verification. Its global preparation
populated P9; after natural diagnostic exit, the detached owner launched the
sole full census `results/wk-20261020T070321Z/` with 16 compiler workers,
eight linkers and four four-vCPU/4-GiB guests. New full counts/delta remain
pending. Canonical IR, BTF and images are borrowed, never copied.

A further 12 host tests (including actual C++ ELF relocation readers) pass,
bringing this restart's host checks to149. A real .ksyms FUNC fixture confirms
that the prior dependency join could exempt a provider as native based on
ELF spelling alone. Without a selected import set, the closed census now
retains every such edge as an eBPF obligation: a missing compiled provider
blocks the load and closure. No body/verifier semantics or object bytes are
rewritten. The watcher uses this join and reruns after compiler changes.
Raw launch receipt: `results/wk-closed-restart-20261020/full-watch-launch.json.gz`.
Rerun:

```sh
python3 experiments/wk-whole-kernel/run.py --jobs 16 --load-jobs 8 --guest-jobs 4 --batch-size 32 --watch
```
