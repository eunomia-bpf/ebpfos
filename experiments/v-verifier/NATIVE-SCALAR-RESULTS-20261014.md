# Checked native scalar results

| Rule / WK group | Size | Newly compiled | Newly admitted | Differential |
|---|---:|---:|---:|---|
| Complete two-word scalar result through caller-owned, initialized result storage / native ABI mismatches | 81 BusyBox roots | **4 (17→21)** | **0 bodies / 0 full loads** | **4,096** complete native C/BPF result records match; NULL/scalar/short buffers reject load-only |

[CSV](NATIVE-SCALAR-RESULTS-20261014.csv) cites `results/v-native-scalar-results-20261014/`: paired group receipts in `{baseline,candidate}/kvm/`, differential outputs/verifier logs in `differential/`, invalid receipts in `negative/kvm/`, and selected inputs/tools/commands in `checks.tar.gz`. Native source bodies and 1,570 preceding prototype graphs remain unchanged. Four recovered compiler losses: `create_pipe_files`, `shmem_get_inode`, `inode_update_time`, `proc_pid_make_inode`. No source mutator executes.

**Still stopped:** `inode_update_time` rejects its nullable inode access at instruction 14; the other three recovered objects lack `anon_pipe_read`, `shmem_getattr`, or `proc_nochmod_setattr`. `inode_set_ctime_current` still fails on the split argument ABI of `inode_set_ctime_to_ts`. The four older V admission regressions remain unresolved. WK containing-run acceptance is pending; newly published 144219 predates this rule.

Two original native C interfaces gain wrappers; compiled bodies stay eBPF. The importer verifies original/result/prefix layouts against actual BTF, preserves prefix contracts and checks the 16-byte scalar-only output through the existing kfunc prototype. Fourteen host controls and 8,192 host pairs pass. Final guards preserve every executed group ELF and differential import byte-for-byte. The initial BPF-frontend fixture had an incompatible sret ABI and was refused; the final fixture uses the actual native C register ABI. Initial retired-input lookup, wrong 27-root selection and Python shadowing refusals remain in raw. No verifier, budget, per-CPU or KOperation changes.

Handoff: `.build/v-native-scalar-results-20261014/image`, [complete definition](native-scalar-results-20261014.def), and the committed type pass.
