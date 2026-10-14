# Serialized BusyBox image rerun

The preceding 1,012-root scoped check is audited and its analysis/CSV are pushed.
This rerun consumes P's physical native ABI image with the same configuration,
four CPUs, 4,096 MiB and unchanged verifier budgets. It retains each tested root
and newly admitted support bodies from the preceding audited run as real eBPF
global callees; registered native edges satisfy other calls.
Admission and closure remain **pending**. Whole-image inputs remain unchanged.

Raw commands and input readback: `results/wk-busybox-open-scope-20261014T093522Z/launch-inputs.json.gz`.
[Key inputs](wk-busybox-open-scope-20261014T093522Z.csv). Compare final named verdicts to
`wk-busybox-open-scope-20261014T065004Z`; changed image/compiler/boundary do not
establish isolated causal attribution. No BusyBox entry execution is claimed.

Actual compiler `9f631f46a`, generic kernel checker `215e4ffe8`, image
`2ffcf02c2e54` and BTF `bfa8c9a99cbd` match the checked stricter-image handoff.
[Build/positive-negative load controls and CSV](wk-native-checker-20261014T092314Z.md).
The source snapshot and lowering tools are complete; canonical source
preparation is active. Host concurrency is two compiler workers and six load
preparation workers, with one eventual KVM worker. This phase supplies no
new per-function admission/closure total and does not modify the older full
run or copy canonical inputs. `identity.json.gz` records actual consumed
inputs and retained eBPF support; the final publisher will audit every root,
its real callees and the same-root comparison before retiring intermediates.
