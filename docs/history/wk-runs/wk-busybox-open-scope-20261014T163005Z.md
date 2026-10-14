# Serialized BusyBox image rerun

The preceding 1,012-root scoped check is audited and its analysis/CSV are pushed.
This rerun consumes P's physical native ABI image with the same configuration,
four CPUs, 4,096 MiB and unchanged verifier budgets. It retains each tested root
and newly admitted support bodies from the preceding audited run as real eBPF
global callees; registered native edges satisfy other calls.
Admission and closure remain **pending**. Whole-image inputs remain unchanged.

Raw commands and input readback: `results/wk-busybox-open-scope-20261014T163005Z/launch-inputs.json.gz`.
[Key inputs](wk-busybox-open-scope-20261014T163005Z.csv). Compare final named verdicts to
`wk-busybox-open-scope-20261014T144219Z`; changed image/compiler/boundary do not
establish isolated causal attribution. No BusyBox entry execution is claimed.

Actual controller readback in `startup-readback/identity-readback.json.gz` confirms zero configuration differences, four guest CPUs and 4,096 MiB. The boundary selector retains 3,311 previously admitted support candidates as real eBPF for rechecking; this is not new admission credit. Six host preparation workers and two compile workers remain the queued recipe. All compiler source/tool hashes will be recorded by the controller before KVM.
