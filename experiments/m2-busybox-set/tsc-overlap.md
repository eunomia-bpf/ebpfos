# Ordered TSC lowering overlap, 2026-10-03

The full `rdtsc_ordered()` x86 alternative looked like a five-function
single-form opportunity in the P-only frontier. The pinned L1 service
`bpf_ebpfos_effect_tsc(1)` has the same ordered TSC semantics, so an exact
planner rule was tested against the matching BusyBox image. The effective
machine-import table already maps that form to `u_tsc_ordered`, overriding the
new planner rule in both arms. The redundant planner rule is removed.

| Same-image five-function arm | BPF compiled | Stock verifier |
| --- | ---: | --- |
| Existing machine rule | 2/5 | Not run |
| Planner rule plus existing machine rule | 2/5 | Not run |

`atime_needs_update` and `current_time` compile in both arms;
`ktime_get_with_offset`, `ktime_get`, and `ktime_get_update_offsets_now`
retain `unmapped_inline_asm`. Both arms use the same frozen compiler plugins
built from `e41ca35d` plus the TSC-only planner trial; only the exact form's
P-table row differs. The machine table selects `u_tsc_ordered` in both arms.
Clang/LLVM is 18.1.3; the linked IR and verifier image match SHA-256
`1ace4c65b32ad5b0f781524ec9af8dea70dc4d1945145c9669e1d0a3b28b172e`.
Raw paired compile evidence is `results/m2-tsc-20261003/{control,candidate}/`.
No guest admission or execution is claimed for this five-function trial.

The latest completed matching-image full set remains **221/993 compiled and
63/993 stock-verifier admitted** in
`results/s-busybox-pointer-fields-20261003/candidate-shared/coverage.tsv`.
Removing the redundant planner rule changes that set by **+0 compiled and
+0 admitted**: it was overridden before lowering. Arena compat isolation is
not verification.
