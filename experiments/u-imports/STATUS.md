# U — effect compiler rules, 2026-10-10

[WK](../wk-whole-kernel/STATUS.md) is the sole whole-image run. Last completed
`212020Z`: **13,893 compiled / 2,829 own-body admitted / 2,602 closure-complete**
of 20,965; no exclusive U attribution. All-eBPF boot/BusyBox remains untested.

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Preserve complete-record copy ABI before address lowering | **1 restored in scoped stock KVM:** `copy_irq_alloc_info`, WK ready-checkpoint store regression. Frozen body rejects at instruction 22; corrected body admits (`processed 36 insns`). **Full WK delta pending.** Rebuild preparation and packet consumers. | **512/512** actual canonical-body outputs match separate four-vCPU native/BPF guests: copy and NULL-source clearing, all 72 bytes, source unchanged. No new write authority or memory representation. |
| Call-scoped lifetimes for compiler-owned scalar packets | **Pending WK.** Restores compilation: `show_stat` (33 packets, **384-byte** stack) and `event_trace_init_fields` (11, **80-byte**, 221 instructions). `perf_event_ksymbol` and `bpf_is_state_visited` still fail stack limits; follow-ups ended. | **256/256** generic mixed-width, sequential/nested-call outputs match separate four-vCPU native/BPF KVM; old pass fails the stack limit. Original-body execution unmeasured. |
| Typed-object memory model | **0; candidate rejected as unsafe.** Allowed pointer field also admits scalar `7`; no new write/provenance contracts or current-task-only binding. | **64/64** valid `device_is_bound` outputs and **5/5** current-task KOperation + original inlined `task_prio` outputs match separate guests. Writes load-only; global BTF ambiguity remains open. [Combined verdicts](../../docs/idioms/kernel-writes.md). |
| Retire per-variable CPU arrays; keep original Linux layout | **0 new functions; blocked.** Stock rejects the whole-DATASEC producer BTF. Removed the dormant array-selection analysis; no substitute representation. | Seven host controls pass **1,436 checks**; both compiler consumers build. No end-state execution claim. [Rule/control](../../docs/idioms/per-cpu-pointers.md). |
| Existing frame-address lowering with matching L1 descriptors | **Pending WK.** Clean kernel pin `c8da94d59`, canonical configuration, image #32. Three affected core bodies compile; 104 RETURNADDR rows are candidates, not predicted admissions. | Four-vCPU KVM: two scalar observations admitted/executed; two dereferences rejected (`invalid mem access 'scalar'`). JIT contains each MOV. No source-PC differential claim. |

## Open and next WK check

Fourteen U loop/store bodies restored. Active `001808Z`: eight former GS admissions fail compilation. Ready checkpoint: eight offset rejections, restored store loss above, five bodies unchecked. CPU losses need sound memory; arrays change Linux addresses. Packet rule repairs `show_stat` compilation; admission pending. Copy fix must precede preparation's memcpy expansion; later BTF repair cannot recover arguments.

106 opcode failures: 104 RETURNADDR (`opcode: 22`) lack canonical descriptors; two also fail ABI. WK needs fresh compilation with `--kernel-build /workspaces/repository/.build/u-endstate-kernel`. Frozen passes/matching BTF emit `stop_one_cpu`, `__kmalloc_cache_noprof`, `__kmalloc_cache_node_noprof`. No native replacement, new representation, full run, loop probe or narrow memory contract.

Latest raw archives (`results/`): `u-frame-image-20261010.tar.gz`,
**`u-copy-regression-20261010.tar.gz`**; earlier archives remain as cited.
Diagnostics/admission/execution remain distinct.
[Packet replay](replay-packet-lifetimes.py) changes one frozen pass.
[Frame image control](../../tests/koperation-frame-image.cpp) is a descriptor
smoke test; [copy control](../../tests/record-copy-regression/README.md) runs the
actual body. Initial BTF failures and recovered serial transport are retained.
Canonical assets stay in place; active L1 build retained.

[Full report/earlier rounds](../../docs/history/2026-10-10-u-imports-rounds.md#copy-abi-report-before-condensation). [Audit](../../results/docs-cleanup-u-copy-abi-report-20261010.tar.gz).
