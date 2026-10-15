# Preserve the callback ABI at a compiled-unit join

| Rule/group | Size | Advanced | New admissions | Lost | Differential/check |
|---|---:|---:|---|---:|---|
| Restore unobserved pointer formals at callback definitions | 2 address-stop pairs | 2 | WK pending | 0 scoped | Both provider bodies LLVM-diff equal; both emit BPF |
| Complete WK172810 ABI frontier | 34 pairs | 2 | WK pending | 0 scoped | 31 previous objects byte-identical; one field-map refusal retained |
| Generic mechanism | 59 controls | — | Unmeasured | 0 | 8,738 host differential pairs;1,028 composition cases |

[Every pair](CALLBACK-IMPORTS-20261015-functions.csv), [counts](CALLBACK-IMPORTS-20261015-counts.csv), [controls](CALLBACK-IMPORTS-20261015-controls.csv), [identities](CALLBACK-IMPORTS-20261015-identities.csv).

`fair_server_init→fair_server_pick_task` stores a callback; `find_lowest_rq→rt_task_fits_capacity` forwards one. Require complete matching source prototypes/register contracts and an actual definition that never observes the erased formal. Restore its source pointer type and retain provider annotations; add no pointer conversion or trust assumption. Existing/future bound scalar callers pass NULL only to that proved unused slot, keeping their producers. Lazily read the selected provider for a real declaration conflict; ordinary unit loading stays streaming. Both combined input groups (four RT/two fair inputs) join and emit BPF.23 real metadata/import controls and prior packet-layout/extension/pointee/helper checks pass.

This is host LLVM/codegen evidence, with no KVM load, original admission, real-entry execution or L1 publication gain. Full checked-dispatch registrations and source-address publication remain separate obligations. The latest completed WK183356 refresh now reports eight own-body losses assigned jointly to P/SC/U/V; their identical typed inputs and changed assembled contexts take priority next. No unique causal attribution to this later rule is claimed.

Raw commands, exact45 terminal units/recipe chains, frozen before/after source/tools, generated controls and failed preparations: `results/sc-callback-imports-20261015/evidence.tar.gz`. No canonical IR/BTF/image is copied; the archive hash is in the identities CSV. The source comparison freezes `a26346987`; WK alone owns subsequent scheduler/full-image acceptance.
