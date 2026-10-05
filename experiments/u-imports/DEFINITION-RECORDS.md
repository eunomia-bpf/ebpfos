# Matching BTF for forward-only definition parameters

The C++ BTF type pass now repairs a definition's pointer parameter when its
source debug record is only a forward declaration and the matching image's
`BTF_KIND_FUNC` gives a complete, compatible outer record. It replaces the
definition's debug function type, retaining its source scope and locals.
It does not change instructions or infer a layout from a name alone.

Paired cut-mode run on nine c58 roots selected for first import prototype
failures, using the same matching c58 image and a four-vCPU KVM guest:

| Type pass | Compiled | Stock admitted | Composed/running | First barrier of `shmem_getattr` |
| --- | ---: | ---: | ---: | --- |
| Before import prototype recovery | 8/9 | 0 | 0 | libbpf incompatible `generic_fillattr` FUNC |
| After `9b10597f` import recovery | 8/9 | 0 | 0 | verifier cannot size FWD `mnt_idmap` argument |
| With definition record recovery | 8/9 | 0 | 0 | verifier rejects typed `struct path` member offset |

The eighth other built roots keep their previous first barriers. The ninth,
`call_proc_get_link`, fails link for a missing native address for indirect
`btf_field_cmp.10642`. The new pass does not alter the nine-root compiled,
admitted, or composed counts. It changes `shmem_getattr`'s emitted entry BTF
from FWD to STRUCT `mnt_idmap`, so the stock verifier can evaluate the later
container access. The remaining five missing kernel VAR BTF failures require
separate import resolution; the two typed container offset failures belong to
pointer provenance/field access work.

Raw builds, per-function stock load diagnostics, and guest summaries:
`results/u-c58-btf-before-20261005/`,
`results/u-c58-btf-after-20261005/`, and
`results/u-c58-btf-outer-20261005/`. The KVM loader only attempted stock
FENTRY load; no binding or composed call ran in this selected round.
The latest completed full 5ed round remains 730 compiled, 12 admitted and
11 running; the current a306 canonical cohort has no completed matching-source
end-to-end round, so this selected c58 result is not a full-cohort delta.

The synthetic BTF test checks the recovered definition against a complete
matching native record, repeat-pass idempotence, and unchanged executable
bytes. Source-record layout cases and the existing BTF type test also pass.
