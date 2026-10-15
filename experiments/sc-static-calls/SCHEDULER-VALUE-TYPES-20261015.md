# Remaining scheduler call types — 2026-10-15

| Rule / complete group | Size | Advanced / admitted / lost | Differential test |
|---|---:|---|---|
| Checked ABI from retained whole-value declarations and typed field/SSA flow | 4 calls / 3 functions | **3 functions advance**, admitted unmeasured, LLVM-validity losses **0** | 50 controls; all 4 native entries encode and production imports agree; no KVM differential run |

Dominating source declarations recover callback types after a reduced parent
signature or an erased receiver loses its field identity. Complete record
descriptions, physical aggregate layout and constant offsets constrain field
loads; every candidate must agree on the call prototype. This selects only the
existing runtime type check's witness. Receiver type facts stay unchanged;
ordinary verifier checks still own memory access, bounds, lifetime and writes.
Four conflicting declarations refuse (three share the physical register ABI),
and three erased cases refuse without whole declarations. Empty registration
rewrites zero sites. Failed test assumptions remain in the raw evidence.

Combined with the two preceding disjoint source checks: **150/152 scheduler
indirect calls lower; 157 distinct source functions advance** including the
earlier function references. Two wider calls remain. These are derived scoped
counts, not a new module/full-image run. P registration, WK admission, execution
at real entries and cost remain pending; no new admission credit.

P: [59 dispatch + 32 reference requests](scheduler-value-types-20261015.requests.json),
[declarations](scheduler-value-types-20261015.def). Only two dispatch types are
new; their [per-entry stock/native choices](SCHEDULER-VALUE-TYPES-20261015-entries.csv)
retain the preceding exact-semantics comparison. No entries are registered here.
[Counts](SCHEDULER-VALUE-TYPES-20261015-counts.csv),
[every group site](SCHEDULER-VALUE-TYPES-20261015-sites.csv).
Raw: `results/sc-scheduler-type-flow-20261015/evidence.tar.gz` (frozen C++, failed
and passing controls, commands, original source slices, generated IR/object/BTF).
Canonical inputs borrowed unchanged (`d391012a6ba4` / `2148e80a7b61`), LLVM 18.1.3,
pahole 1.25. No verifier, KOperation or runtime dispatch change.
