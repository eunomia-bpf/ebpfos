Archived from archive/experiments/m3-components; canonical location: archive/experiments/m3-components.
The original entry and historical links remain compatibility aliases.

# Source/BTF component census

The current C++ ownership, discovery and BTF tools analyze the canonical
linked IR and matching image selected by
[`canonical.json`](../../../experiments/m2-busybox-set/canonical.json). Python `rerun.py`
orchestrates those tools and renders reports; it generates no product code.

```sh
python3 archive/experiments/m3-components/rerun.py \
  --run results/m3-census-<date>
```

The manifest and TSVs retain candidate components, BTF layout versions,
ops-table evidence, typed exports/imports, observed field readers/writers and
unresolved accesses. `field-ownership.tsv` records candidate field ownership,
ambiguity and overlapping layouts. These are source-analysis facts; they
grant no write authority, prove no exclusive lifetime and establish no
compiler/verifier admissions.

The C++ migration/version passes and their host tests remain. Native live
object export, arena takeover and native publication workloads are removed.
Their old [recipes and reports](../../history/toolchain-before-end-state/retired-takeover/experiments/m3-components)
are history. Current effect and switching designs are in
[`docs/idioms/`](../../../docs/idioms); progress is closure-complete under the
[`implementation plan`](../../../docs/implementation.md).
