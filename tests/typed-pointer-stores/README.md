# Generic typed-store diagnostic

**Failed diagnostic; do not land this patch.** NULL into stock-never-NULL
`task_struct.group_leader` admits; never executed. Implementation stopped.

The renewed option-(b) control uses `l1-read-facts-control.patch`, which reuses
stock read-side field predicates for store nullability. It is a separate
diagnostic, not the failed patch's replacement in the product kernel. The
expanded matrix selects four stock-never-NULL task fields and an immediate
NULL store (`cgroups` is absent from this configured source and untested);
wrong-value or expired-pointer admissions stop the runner. Its
persistent-publication check still rejects unmodeled list/LRU writes. See
[retry evidence](../../experiments/u-imports/typed-store-read-facts-20261010.md).

This is the decisive control for the approved option (b), using the canonical
configuration and unchanged verifier budgets. The archived `l1-control.patch`
adds a generic value-aware check before access hooks, function-scoped L1 field
authority, and a fixture-only typed context/test runner. It is not a component
runtime and must not remain in the product kernel. Cross-object lifetime and
ordinary-field ownership transfer are deliberately rejected when unmodeled.

Apply the patch to kernel `286c34d8b17eef102e5e6f235f85dc34032fb309`, build with
LLVM 18 and the canonical configuration plus L1 options, then:

For the renewed control, apply `l1-read-facts-control.patch` instead of
`l1-control.patch`. Use `u-typed-store-read-facts-kernel` and
`u-typed-store-read-facts-control` as the respective build directories and
`results/u-typed-store-read-facts-20261010` as the output below. Do not apply
both patches.

```sh
python3 -P tests/typed-pointer-stores/run.py \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --image .build/u-endstate-kernel/arch/x86/boot/bzImage \
  --btf .build/u-endstate-kernel/vmlinux \
  --types-plugin .build/u-typed-pointer-store-control/types.so \
  --build .build/u-typed-pointer-store-control \
  --out results/u-typed-pointer-stores-20261010
```

Build `types.so` from `tools/componentizer/btf_type_pass.cpp` with LLVM's shared
plugin flags and the **PIC** libbpf `sharedobjs/libbpf-in.o`. Source preparation
uses three selected real canonical functions, not a whole-image round. Globals
retain named BTF parameters and independent verification; no static fallback
counts. The raw instruction matrix has valid program BTF, independent global
writers, actual reference acquisition/release and RCU lock/unlock. Negative
programs are never executed. The native read oracle runs original IR separately.
Read differential execution is not list-topology equivalence.

`--prepare-only` compiles without launching a guest; `--prepared` regenerates
field tables against the final image BTF and uses these prepared objects.
Extract the results with `report.py RAW CSV`. The analysis and CSV live next to
[the U report](../../experiments/u-imports/typed-pointer-stores-20261010.md).

The final counterexample uses `--prepared --nullability-only`; it launches only
the candidate guest and runs no program. The main matrix was completed first.
See the analysis for the recovered tar/base64 transport error.
