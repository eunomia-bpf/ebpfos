# Serialized BusyBox image rerun

The preceding 1,012-root scoped check is audited and its analysis/CSV are pushed.
This rerun consumes P's physical native ABI image with the same configuration,
four CPUs, 4,096 MiB and unchanged verifier budgets. It retains each tested root
and newly admitted support bodies from the preceding audited run as real eBPF
global callees; registered native edges satisfy other calls.
Admission and closure remain **pending**. Whole-image inputs remain unchanged.

Raw commands and input readback: `results/wk-busybox-open-scope-20261014T181433Z/launch-inputs.json.gz`.
[Key inputs](wk-busybox-open-scope-20261014T181433Z.csv). Compare final named verdicts to
`wk-busybox-open-scope-20261014T163005Z`; changed image/compiler/boundary do not
establish isolated causal attribution. No BusyBox entry execution is claimed.

Startup readback: `results/wk-busybox-open-scope-20261014T181433Z/startup-readback.json.gz` records frozen compiler `43ee06c3ab9513579fdd7a91383aabed3c3e5aa8`, matching image `fd75117ab8d10276aa3774371bbf6ec8428de7baa66cb36872ea2e9914d62a21` and BTF `de8a329e98fd0eeb2653715a0284b297196d1b8bb4d22ade1e71fc6c33f1528e`. Actual configuration delta is empty; four CPUs/4,096 MiB and checker `215e4ffe8` remain unchanged. The retained candidate set has 3,310 previously admitted bodies, including 99 named admissions from the immediately preceding scope; necessary callees receive fresh compilation/named checks, and no admission credit transfers. The 5,526-entry deeper-boundary queue follows this result's audited publication. The new U nullable-input changes are later than this frozen compiler pin. Compilation and verifier verdicts remain pending.
