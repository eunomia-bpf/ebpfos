# Native body ABI export

| Group / generic rule | Size | Newly compiled | Newly admitted | Check |
|---|---:|---:|---|---|
| C entry around the actual optimized native body, preserving live formal types and contracts | 22 BusyBox caller roots | 12 | Unmeasured; WK | 13 generic controls; 4,096 generic host result/store comparisons; 22 paired prototype imports; KVM registration |

[Caller CSV](native-physical-abi-20261014.csv), [counts](native-physical-abi-20261014-summary.csv), [definition](native-physical-abi-20261014.def).
WK's scoped native-ABI ranking puts `__mutex_unlock_slowpath` first: 22 roots.
Its real optimized body takes one pointer; retained source BTF describes two
arguments. The C entry calls that unchanged body with its actual convention and native
types; erased pointer/contracted formals and differing return types refuse.
All 78 original functions/declarations compare unchanged. Final BTF: one
`mutex *` argument, void result.

Six remaining roots need SC's indirect target sets. Four need other native
prototypes: `fdget_pos` (two), `perf_event_stop` and `try_get_uprobe`.
V keeps caller pointer/layout/extent obligations. A separate diagnostic finds
WK's extra `file.f_ebpfos_route` field (168 versus 160 bytes); this registration
does not establish compatibility of those complete caller type graphs.

WK handoff: `.build/p-native-physical-abi-20261014/image`, bzImage SHA
`118ac3412be97f2180bfa7bfed2c840cb3145f7e40825994f88567319904241a`, with the definition above.
The final owned KVM boot registers **1,549 IDs, return 0**, then reclaims the
guest. Boundary availability stays **1,410 / 1,480**, 70 unavailable.
No Linux entry differential or execution, verifier change, new KOperation or
whole-image batch. Caller body admission is for WK.

Compressed raw: `results/p-native-physical-abi-20261014/`; frozen compiler
`bd50987d7b379309b147975c57983934649b2d8e`, kernel `00643093e`.
Raw retains builds/boots, 44 paired imports, selected full lowering and failures.
The mixed live/frozen Python attempt is retained separately; the reported
12 compilations use the frozen recipe.
