# Checked direct pointers and scalar argument storage

| Rule / WK group | Group size | Newly admitted | Differential |
|---|---:|---:|---|
| Keep every pointer in a checked register; packet only integers / unsupported argument ABI | 27 compilation regressions | **0**; compilation **12→20 (+8)**; full loads **1→1** | **4,096** complete result/store records match native Linux; NULL/scalar pointer controls reject, load-only |

[CSV](NATIVE-PERMUTED-PACKETS-20261014.csv) cites raw `results/v-native-permuted-packets-20261014/`: final receipts `baseline/kvm/2.tar.gz` and `candidate/kvm/2.tar.gz`, compiler/export/control evidence `checks.tar.gz`, and paired `differential/execution-final-{native,bpf}-execution.txt.gz`. This checks every [WK112157 compilation loss](../../archive/history/wk-runs/wk-busybox-open-scope-20261014T112157Z-result/cohort-changes.csv). Both compiler arms share frozen source/supporting stages; the packet binding differs. Corresponding native C exports use checker `215e4ffe8`, four CPUs/4 GiB and unchanged budgets. No whole-image preparation or batch was run.

Eight additional exports preserve the original C ABI in a five-argument native wrapper. Every source call, matching-image prototype, pointer type/name and integer packet layout is checked; annotations/contracts, excessive pointers and incomplete mappings refuse reordering. Existing exports remain. All 806 original functions in nine modified modules and 1,570 previous BTF prototype graphs stay unchanged. Nine host controls and 8,192 host pairs pass. Refused inputs emit no duplicate IR.

**Still stopping admission:** `simple_offset_add` reaches its own body, then rejects the native call at instruction 25: `R1 must be referenced or trusted`. `__get_vm_area_node` fails its entry argument description. Seventeen objects lack bindings before root checks; seven roots still fail code generation. `__x64_sys_mmap` retains admission; four older admission regressions remain unresolved. The initial `entry`→`entry1` BTF-name refusal is retained; source debug names fix it without relaxing the check.

The differential exercises a generic original seven-argument native arithmetic/store body through its registered C wrapper, including a moved pointer and narrow/wide values. Its separate test image adds one native entry; production excludes it. This demonstrates the tested ABI, not Linux entry/BusyBox replacement execution. Invalid controls are never executed. WK containing acceptance is pending.

WK handoff: `.build/v-native-permuted-packets-20261014/image-final/` and [complete native definition](native-permuted-packets-20261014.def). No kernel, KOperation or per-CPU lowering change. Raw is compressed; canonical IR/BTF/images were read in place.

Publication: default CSV CRLF stopped the staged check before commit; explicit LF preserves all 92 parsed rows. The reconstructed initial format and reproduced refusal are compressed under raw `publication/`; no execution changes.
