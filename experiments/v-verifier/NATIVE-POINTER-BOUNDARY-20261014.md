# Native boundary regressions and ABI groups

| Rule / group | Size | Newly admitted | Differential / validation |
|---|---:|---:|---|
| Regression coverage for WK `05d5c1345` argument diagnostics | 86 | 0 | Replay saved WK KVM logs: 85 struct-argument + one NULL-pointer stop; 75 coherent-snapshot host parser/report tests pass |
| Source/image native ABI census | 105 roots / 55 callees | 0 | Host only: first mismatch is argument count 57, argument type 27, return type 21 |

[Key CSV](NATIVE-POINTER-BOUNDARY-20261014.csv) retains old/new messages and every ABI root. Four formerly admitted V bodies still reject: `find_task_by_pid_ns` → `xarray`, `find_mergeable_anon_vma` → `ma_state`, `mmap_action_prepare` → `vm_area_desc`, `prep_new_page` → `page`. Their saved native calls receive bounded memory instead of the referenced/trusted BTF object required by the stock kfunc checker. Extent or source layout alone cannot supply that provenance. No compiler type rule is accepted by this reporting repair.

The largest ABI subgroup includes `__mutex_unlock_slowpath` (22 callers): source `void(ptr)` versus registered `void(ptr,u64)`. Restoring missing values or changing a declaration cannot establish a callable native ABI; matching native exports are required. Original type/trust checks remain.

Raw: `results/v-native-pointer-boundary-20261014/` cites WK's unchanged `results/wk-busybox-open-scope-20261014/kvm/*.tar.gz` members and contains compressed scoped host census/tests. WK image `2922b6f3174a`; no new KVM, whole-image compilation/load or entry execution. Admission deltas remain zero; the preceding AVX rule still awaits a containing WK run.

Two earlier mixed snapshots retained 75-test runs with one byte-count matcher failure; capturing parser and base tests from one commit restores consistency. WK landed the shared diagnostic repair during this replay; this step adds regression coverage and the complete ABI census, with zero admission credit.
