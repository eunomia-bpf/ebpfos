# Same-image static kfunc-set membership (2026-10-02)

The planner image has seven native Linux provider FUNC IDs in its BTF import
report. An ELF audit of that exact `vmlinux` decoded all 27 resolved
`__BTF_ID__set8__*` symbols in `.BTF_ids`. None contains any of the seven
provider IDs. As a positive control, BTF FUNC ID 66638 for
`bpf_arena_alloc_pages` occurs once in `arena_kfuncs`. The image SHA-256 is
`da6a3d3c7df3150d6ed1c069f3ea39fc3c57480d93435175883a01679bc4b100`.

This same-image result narrows the earlier KVM finding: the guest used a
different image and denied all seven direct kfunc calls, while the planner
image's static built-in set8 data also has no matching provider entry.
Absence from these static vmlinux sets does not prove that a module cannot
register a kfunc later, nor does BTF membership alone establish valid
arguments, ownership, lifetime, or admission in a program type. The
component contract and cut are unchanged. This audit did not boot a guest.

Raw per-provider and control tables, tool output and input hashes are under
`results/p-set8-membership-20261002/`. Reproduce:

```sh
python3 tools/componentizer/plan/btf_set8_membership.py \
  --image results/p-planner-20261001/build/vmlinux \
  --imports archive/experiments/p-planner/import-btf-checks.tsv \
  --out results/p-set8-membership-20261002/provider-set8.tsv
```
