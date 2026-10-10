# Same-image BTF and static kfunc sets for proposed services (2026-10-02)

The 18 distinct consumer/provider service pairs use 17 native Linux callee
names. In the planner's exact `vmlinux`, all 17 have one BTF FUNC record whose
coarse return and argument ABI shape matches the consumer LLVM signature.
None of those FUNC IDs appears in any of the 27 resolved static
`__BTF_ID__set8__*` symbols. The same scanner finds the known
`bpf_arena_alloc_pages` control (FUNC ID 66638) in `arena_kfuncs`. The image
SHA-256 is `da6a3d3c7df3150d6ed1c069f3ea39fc3c57480d93435175883a01679bc4b100`.
An altered LLVM-signature fixture reports one coarse ABI mismatch.

The BTF match is only an opaque-pointer ABI check. Static set8 absence is
evidence against direct built-in kfunc binding of these native names in this
image; it does not rule out later module registration or a separate generic
L1 service. No guest verifier or execution result is claimed. Contract
classification, cut counts and the 337-candidate screen are unchanged.
Raw per-pair data and image identity are under
`results/p-service-btf-20261002/`.

```sh
python3 tools/componentizer/plan/service_btf_compare.py \
  --services results/p-service-dwarf-20261002/service-dwarf.tsv \
  --image results/p-planner-20261001/build/vmlinux \
  --probe results/p-import-btf-20261002/btf-function-probe \
  --out results/p-service-btf-20261002/service-btf.tsv
```
