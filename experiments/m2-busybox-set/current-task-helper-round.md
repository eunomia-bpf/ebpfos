# Exact current-task lowering, matching-image BusyBox set

The generator now assigns the exact `movq %gs:${1:a}, $0` current-task form
(`i64 (ptr)`, form 294) to the existing `current_task` compiler rule. That rule
calls stock BPF helper 158 (`bpf_get_current_task_btf`) and preserves its typed
task pointer. The previous lowering used `kop_current_task`. Other forms keep
their existing rules.

| Matching-image set | BPF objects | Stock-verifier passes |
| --- | ---: | ---: |
| Previous full run | 163/1,021 | 49/1,021 |
| This full run | 163/1,021 | 50/1,021 |
| Change | 0 | +1 |

The one new pass is `inode_init_owner` (previously `verifier_line_info`). No
function lost compilation or verifier admission. Seven other load failures
advanced from line or function-info errors to pointer-type checks; they remain
failures. The 1,021 exact-name selection, LTO IR, kernel image, and pinned
compiler passes match the preceding full run. Clang/LLVM 18.1.3 emitted the
objects; stock kernel 7.1.8 loaded them in two real four-vCPU KVM guests, both
reaching `F_GUEST_END` (100 and 63 cases).

Raw coverage and guest logs: `results/m2-busybox-current-helper-20261003/full/`.
Previous coverage and guest log: `results/r-current-set-20261003/full/`.
The generator's output for form 294 was checked before the full run. These are
synthetic per-function entry loads; verifier admission is not live BusyBox
execution, and arena isolation is not verification.
