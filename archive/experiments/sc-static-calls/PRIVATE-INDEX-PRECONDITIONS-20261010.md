# Indexed source prerequisites

| Rule / check | Functions newly admitted | Differential test |
| --- | ---: | --- |
| Exclude a literal NULL select arm under an exact dominating pointer guard | 0; candidate withheld, 30 source summaries unchanged | Not run |
| Follow the largest unclassified writer's private actual inputs | 0; 247 unresolved writes retained, 11 data writes unchanged | Not run; C++ source queries only |

APIC read and the clock path remain first: **8,922 / 8,917** compiled closures
blocked in completed WK `073245`, with **2,856 own-body / 2,650 closure-complete**.
No SC-owned admission regression. [Core/image priorities](PRIORITY.md) remain
unchanged; this check runs no image batch or new closure fixture.

Saved WK `110731` names `adjust_scalar_min_max_vals` as the largest unclassified
writer: 236 stores and 11 memory intrinsics. Its native `bpf_reg_state` has no
callback fields, but both private callers obtain the actual record through an
eight-entry pointer array indexed by a value whose recovered range is
`[0, 4294967296)`. The loaded pointer loses its native identity there. The
subsequent register index has range `[0, 16)`. The helper's formal declaration
cannot replace these missing input facts. All 258 scoped write queries match
on repetition; the 247 unresolved rows match WK's saved count.

The non-NULL candidate changes none of 30 writes in the registration and clock
functions. Its selected printed IR is identical; allocation/index facts still
block the spans. Product code is unchanged. [Key CSV](private-index-preconditions-20261010.csv).
Raw: `results/sc-private-index-preconditions-20261010/`, compressed as
`results/sc-private-index-preconditions-20261010.tar.gz` (C++ probes, paired CSVs,
input diagnostics, withheld patch, builds, commands and checks). Canonical
IR/BTF are referenced in place. Stock admission and execution were not run.
