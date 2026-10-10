# U — effect compiler rules, 2026-10-10

[WK](../wk-whole-kernel/STATUS.md) is the sole whole-image run. Last completed
`001808Z`: **13,851 compiled / 2,813 own-body admitted / 2,605 closure-complete**
of 20,965. Compared with `212020Z`: -42 compiled, -16 admitted (37 gained,
53 lost), +3 closed. No exclusive U attribution; all-eBPF boot/BusyBox untested.

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Preserve complete-record copy ABI before address lowering | **1 restored in scoped stock KVM:** `copy_irq_alloc_info`, WK ready-checkpoint store regression. Frozen body rejects at instruction 22; corrected body admits (`processed 36 insns`). **Full WK delta pending.** Rebuild preparation and packet consumers. | **512/512** actual canonical-body outputs match separate four-vCPU native/BPF guests: copy and NULL-source clearing, all 72 bytes, source unchanged. No new write authority or memory representation. |
| Call-scoped lifetimes for compiler-owned scalar packets | **Pending WK.** Restores compilation: `show_stat` (33 packets, **384-byte** stack) and `event_trace_init_fields` (11, **80-byte**, 221 instructions). `perf_event_ksymbol` and `bpf_is_state_visited` still fail stack limits; follow-ups ended. | **256/256** generic mixed-width, sequential/nested-call outputs match separate four-vCPU native/BPF KVM; old pass fails the stack limit. Original-body execution unmeasured. |
| Typed-object memory model | **0; candidate rejected as unsafe.** Allowed pointer field also admits scalar `7`; no new write/provenance contracts or current-task-only binding. | **64/64** valid `device_is_bound` outputs and **5/5** current-task KOperation + original inlined `task_prio` outputs match separate guests. Writes load-only; global BTF ambiguity remains open. [Combined verdicts](../../docs/idioms/kernel-writes.md). |
| Retire per-variable CPU arrays; keep original Linux layout | **0 new functions; blocked.** Stock rejects the whole-DATASEC producer BTF. Removed the dormant array-selection analysis; no substitute representation. | Seven host controls pass **1,436 checks**; both compiler consumers build. No end-state execution claim. [Rule/control](../../docs/idioms/per-cpu-pointers.md). |
| Existing frame-address lowering with matching L1 descriptors | **Pending WK.** Clean kernel pin `c8da94d59`, canonical configuration, image #32. Three affected core bodies compile; 104 RETURNADDR rows are candidates, not predicted admissions. | Four-vCPU KVM: two scalar observations admitted/executed; two dereferences rejected (`invalid mem access 'scalar'`). JIT contains each MOV. No source-PC differential claim. |

## Open and next WK check

Fourteen earlier U loop/store bodies restored. The completed round's
[53 admission losses](wk-001808-losses.csv), extracted from
`results/wk-20261010T001808Z/per-function.jsonl.gz` and its function delta:
eight GS compilation failures; 13 offset body rejections; three scalar-pointer
body rejections; the copy store loss above; one return-register body stop
(`map_lsapic_id`, instruction 17, **`R0 !read_ok`** recovered from the cached
verifier member); **27 bodies
unmeasured** after entry/earlier checks exhausted loop or instruction limits.
These are verdict scopes, not per-rule attribution. CPU losses need sound
memory; arrays change Linux addresses. The frozen round predates the packet
and copy repairs; their next full-run admission remains pending. Copy repair
must precede preparation's memcpy expansion.

WK's diagnostic parser omitted `!read_ok`; its fix passes **49 host report
tests**, including this observed named-body failure. Admission counts are
unchanged. The CSV preserves both the frozen empty message and its recovery.

106 opcode failures: 104 RETURNADDR (`opcode: 22`) lack canonical descriptors; two also fail ABI. WK needs fresh compilation with `--kernel-build /workspaces/repository/.build/u-endstate-kernel`. Frozen passes/matching BTF emit `stop_one_cpu`, `__kmalloc_cache_noprof`, `__kmalloc_cache_node_noprof`. No native replacement, new representation, full run, loop probe or narrow memory contract.

## Evidence extracts

[Control counts/verdicts/timings](control-results-20261010.csv) and
[priority outputs](current-task-priority-20261010.csv) extract the retained
summaries and copy admission audit. Each CSV is under 18 KB. The priority
extract includes the canonical guest's `-524` test-run failure and the later
five matching L1 outputs; it establishes valid-task reads only.

Raw archives under `results/`, retained: `u-copy-regression-20261010.tar.gz`
(actual copy admission/execution); `u-packet-lifetimes-20261010.tar.gz`
(generic ABI differential); `u-packet-core-replay-20261010.tar.gz` and
`u-packet-state-replay-20261010.tar.gz` (compilation positives/negatives);
`u-frame-image-20261010.tar.gz` (descriptor control);
`u-percpu-retirement-20261010.tar.gz` (host checks);
`u-typed-memory-20261010.tar.gz` (unsafe candidate and valid-object reads);
`u-current-task-control-20261010.tar.gz` (GS/task differential).
Diagnostics/admission/execution remain distinct; no new control was run for
this extraction, and no raw data was deleted.
[Packet replay](replay-packet-lifetimes.py) changes one frozen pass.
[Frame image control](../../tests/koperation-frame-image.cpp) is a descriptor
smoke test; [copy control](../../tests/record-copy-regression/README.md) runs the
actual body. Initial BTF failures and recovered serial transport are retained.
Canonical assets stay in place; active L1 build retained.

[Full report/earlier rounds](../../docs/history/2026-10-10-u-imports-rounds.md#copy-abi-report-before-condensation). [Audit](../../results/docs-cleanup-u-copy-abi-report-20261010.tar.gz).
