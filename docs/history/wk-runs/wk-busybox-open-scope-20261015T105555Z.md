# Serialized BusyBox image rerun

The preceding 1,012-root scoped check is audited and its analysis/CSV are pushed.
This rerun consumes P's physical native ABI image with the same configuration,
four CPUs, 4,096 MiB and unchanged verifier budgets. It retains each tested root
and newly admitted support bodies from the preceding audited run as real eBPF
global callees; registered native edges satisfy other calls.
Admission and closure remain **pending**. Whole-image inputs remain unchanged.

Raw commands and input readback: `results/wk-busybox-open-scope-20261015T105555Z/launch-inputs.json.gz`.
[Key inputs](wk-busybox-open-scope-20261015T105555Z.csv). Compare final named verdicts to
`wk-busybox-open-scope-20261015T085237Z`; changed image/compiler/boundary do not
establish isolated causal attribution. No BusyBox entry execution is claimed.

One compiler follow-up is queued behind this run’s completed audit, exact pushed analysis/CSV and intermediate retirement. It coalesces committed compiler changes after02e3cac51 at launch, retains the current5b663475275d image/configuration/limits and real newly admitted support, and skips if no compiler change remains. The current controller and sole whole-image watcher continue. No extra compiler or KVM run has started. Raw queue receipt/controller: `results/wk-busybox-open-scope-20261015T105555Z/queued-compiler-followup-{request.json,controller.py}.gz`.
