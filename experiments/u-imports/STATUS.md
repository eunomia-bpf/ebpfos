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

## Regressions and next WK check

The original **fourteen U loop/store regression bodies are restored**.
Active `001808Z` has eight previously admitted GS bodies failing compilation.
The ready checkpoint has eight offset rejections, the store loss restored
above, and five **not checked** before their bodies. CPU losses need a sound
memory model; arrays would change Linux addresses. The `show_stat` loss is
repaired by the packet rule above; WK must measure admission in its next run.
No full run, new loop probe or narrow memory contract was launched. The copy
fix must apply before preparation expands the source memcpy; changing only
the later BTF pass cannot recover the lost argument meaning.

Of 106 active opcode failures, 104 report RETURNADDR (`opcode: 22`); the
existing frame lowering needs descriptors absent from the canonical image.
WK can select the verified matching image/BTF with
`--kernel-build /workspaces/repository/.build/u-endstate-kernel`; fresh
compilation is required. `stop_one_cpu`, `__kmalloc_cache_noprof` and
`__kmalloc_cache_node_noprof` emit using frozen WK passes and this image BTF.
The other two opcode rows also have call-ABI failures. No native replacement
or new memory representation was added.

Latest raw archives (`results/`): `u-frame-image-20261010.tar.gz`,
**`u-copy-regression-20261010.tar.gz`**; earlier archives remain as cited.
Summaries distinguish diagnostics, admission and execution.
[Packet replay](replay-packet-lifetimes.py) changes one frozen pass.
[Frame image control](../../tests/koperation-frame-image.cpp) is a descriptor
smoke test; [copy control](../../tests/record-copy-regression/README.md) runs the
actual body. Initial BTF failures and recovered serial transport are retained.
Canonical assets stay in place;
only the active L1 kernel build is retained.

[Earlier rounds and the incomplete `init_rt_rq` execution](../../docs/history/2026-10-10-u-imports-rounds.md#status).
