# Ops-table packages

`generate.py` joins an ops table in lane P's `p-plan-1` contract to the pinned
kernel's raw BTF. BTF supplies member offsets and callable prototypes; the
planner supplies the exact table initializer targets; the generated route
header supplies runtime method numbers. The result records the BTF member
name and prototype beside each planner target for review.

```sh
python3 tools/componentizer/package/generate.py \
  --btf results/<run>/btf.raw \
  --contract experiments/p-planner/contract.yaml \
  --table dummy_netdev_ops \
  --route-header kernel/kernel/ebpfos/netdev-route-generated.h \
  --out results/<run>/dummy-package
```

The output contains `package-plan.json` and `method-mask.txt`. This stage
does not make a loadable package yet. Arena compat execution provides
isolation, not verification; admission requires the stock kernel verifier.
