# Ops-table packages

`generate.py` joins an ops table in workstream P's `p-plan-1` contract to the pinned
kernel's raw BTF. BTF supplies member offsets and callable prototypes; the
planner supplies the exact table initializer targets; the generated route
header supplies runtime method numbers. The result records the BTF member
name and prototype beside each planner target for review. Executable frame
adapters cover file and network device routes. Block and blk-mq plans retain
their BTF methods and masks, but their scalar frames need a source-compatible
pointer adapter before an unchanged callback can execute. Ops-table BTF
alone does not encode that runtime ABI.

```sh
python3 tools/componentizer/package/generate.py \
  --btf results/<run>/btf.raw \
  --contract archive/experiments/p-planner/contract.yaml \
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
`provider.descriptor.bin`, effect relocation IDs and a C include
for the loader. The route mask is emitted alongside them. The KVM oracles can
consume the package directory through `M2_GENERATED_PACKAGE_DIR` or
`M3_GENERATED_PACKAGE_DIR`. Arena compat execution provides isolation, not
verification; admission requires the stock kernel verifier.

Numeric effect BTF IDs belong to the kernel image used at load time. When a
package is reused with a later image, run `rebind.py --object provider.bpf.o
--btf current-btf.raw --out deployment-records` and load its fresh
`effect-ids.bin` and `effect-names.h`. The tool derives the ordered import
names from the ELF object; an import absent from the target BTF fails before
load. The M3 char KVM runner performs this rebinding for supplied packages.

`build.py` runs the source compiler, effect lowering, method extraction,
wrapper generation, BPF link and sealing in one command. It probes each
network or block route method separately; methods whose lowering, frame
mapping or BPF codegen fails are omitted with a raw `unsupported.txt` and
compiler log. A foreign-object
contract is located by its root symbol, so a package build does not name a
driver-specific lowering script. A generated wrapper is not an execution
claim: unresolved callback imports prevent a package from being emitted. For example:

```sh
python3 tools/componentizer/package/build.py \
  --btf results/<run>/btf.raw \
  --contract archive/experiments/p-planner/contract.yaml \
  --source drivers/net/dummy.c --table dummy_netdev_ops \
  --route-header kernel/kernel/ebpfos/netdev-route-generated.h \
  --build .build/kernel-x86_64 --out results/<run>/dummy
```

`--frontend x86` consumes normal Clang x86 Kbuild IR (`--source-ir` or
`--x86-build`) and applies P's closure/asm lowering and U's bound-import
pass (`--x86-plugin`, `--import-plugin`, `--bound-pairs`). The generic arena
ABI pass can be supplied as `--abi-plugin`. The 19-row driver uses
`--generated-packages --x86-ir` and records the chosen package front end and
both method masks. It keeps the generated package with broader route
coverage; an x86 source compile alone is not a verifier or takeover pass.
