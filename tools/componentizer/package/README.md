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

The output contains `package-plan.json`, `method-mask.txt` and, for supported
route frame families, `wrapper.c`. A grouped file-class package takes repeated
`--table` arguments and a deployment `--handle-base`. Tables omitted from P's
selected four-object cut can be discovered from their C initializer with
`--source`; the plan marks that source of evidence explicitly. The generator
does not invent ownership or effect contracts for those tables.

After linking the lowered source methods and wrapper into a BPF ELF, use
`seal.py --object ... --btf ... --plan ... --out ...` to emit `provider.bpf.o`,
`provider.descriptor.bin`, `policy.bin`, effect relocation IDs and a C include
for the loader. The route mask is emitted alongside them. The KVM oracles can
consume the package directory through `M2_GENERATED_PACKAGE_DIR` or
`M3_GENERATED_PACKAGE_DIR`. Arena compat execution provides isolation, not
verification; admission requires the stock kernel verifier.
