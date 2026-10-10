# U — effect compiler rules, 2026-10-10

[WK](../wk-whole-kernel/STATUS.md) is the sole whole-image run. Last completed
`001808Z`: **13,851 compiled / 2,813 own-body admitted / 2,605 closure-complete**
of 20,965. Compared with `212020Z`: -42 compiled, -16 admitted (37 gained,
53 lost), +3 closed. No exclusive U attribution; all-eBPF boot/BusyBox untested.

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Preserve complete-record copy ABI before address lowering | **1 restored in scoped stock KVM:** `copy_irq_alloc_info`, WK ready-checkpoint store regression. Frozen body rejects at instruction 22; corrected body admits (`processed 36 insns`). **Full WK delta pending.** Rebuild preparation and packet consumers. | **512/512** actual canonical-body outputs match separate four-vCPU native/BPF guests: copy and NULL-source clearing, all 72 bytes, source unchanged. No new write authority or memory representation. |
| Call-scoped lifetimes for compiler-owned scalar packets | **Pending WK.** Restores compilation: `show_stat` (33 packets, **384-byte** stack) and `event_trace_init_fields` (11, **80-byte**, 221 instructions). `perf_event_ksymbol` and `bpf_is_state_visited` still fail stack limits; follow-ups ended. | **256/256** generic mixed-width, sequential/nested-call outputs match separate four-vCPU native/BPF KVM; old pass fails the stack limit. Original-body execution unmeasured. |
| Typed-object memory model | **0; candidate rejected as unsafe.** [Four options, recommendation and decisive control](../../docs/idioms/memory-model.md) await the operator. Proposed value/lifetime-aware extension requires changing P3; no implementation. | **64/64** valid `device_is_bound` outputs and **5/5** current-task outputs match separate guests. U's corrected BTF independently validates read globals; PX2's fallback does not. Writes unsafe/load-only. [Combined verdicts](../../docs/idioms/kernel-writes.md). |
| Retire per-variable CPU arrays; keep original Linux layout | **0 new functions; blocked.** Stock rejects the whole-DATASEC producer BTF. Removed the dormant array-selection analysis; no substitute representation. | Seven host controls pass **1,436 checks**; both compiler consumers build. No end-state execution claim. [Rule/control](../../docs/idioms/per-cpu-pointers.md). |
| Existing frame-address lowering with matching L1 descriptors | **Pending WK.** Clean kernel pin `c8da94d59`, canonical configuration, image #32. Three affected core bodies compile; 104 RETURNADDR rows are candidates, not predicted admissions. | Four-vCPU KVM: two scalar observations admitted/executed; two dereferences rejected (`invalid mem access 'scalar'`). JIT contains each MOV. No source-PC differential claim. |

## Open and next WK check

Fourteen earlier bodies restored. Completed [53 losses](wk-001808-losses.csv), from WK per-function rows/delta: eight GS compile failures, 13 offset rejections, three scalar-pointer rejections, copy store loss above, one `map_lsapic_id` return-register stop (instruction 17, cached **R0 !read_ok**), 27 bodies unmeasured after entry/earlier limits. Not rule attribution; CPU memory remains unresolved, arrays alter addresses. Round predates copy/packet fixes; their next admission pending. Copy ABI repair must precede memcpy expansion.

Packet integration: WK trial `033216` retained old packet SHA `c9720afb`; it does not test the repair. Scoped replay of only the two cached canonical bodies with active `035509`’s exact recipe, rebuilt packet SHA `32997c40`, emits both (384/80-byte stack). Host diagnostic only; no load/execution or exclusive gain claim. [Two-row extract](packet-wk-integration-20261010.csv); commands, full identities, logs/disassembly: `results/u-packet-wk-integration-20261010.tar.gz`, retained `summary.json`. WK’s own partial `035509` records now independently confirm **221/1,061 emitted instructions** for `event_trace_init_fields`/`show_stat`; both remain `verification: pending`. The extract retains those original row paths. No admission delta or new compiler rule.

Parser omitted !read_ok; fix: 49 host tests, no admission change. CSV retains empty/recovered messages. Of 106 opcode failures, 104 RETURNADDR (`opcode: 22`) lack descriptors; two also fail ABI. WK needs fresh compilation with `--kernel-build /workspaces/repository/.build/u-endstate-kernel`; frozen passes/BTF emit `stop_one_cpu`, `__kmalloc_cache_noprof`, `__kmalloc_cache_node_noprof`. No representation/native substitute/full run.

[Control extract](control-results-20261010.csv), [priority extract](current-task-priority-20261010.csv), each <18 KB: canonical -524 test-run failure/later five valid-task outputs retained. Raw archives/control recipes, initial BTF/serial failures and incomplete init_rt_rq execution remain in [full history](../../docs/history/2026-10-10-u-imports-rounds.md#completed-loss-scope-report-before-condensation). No new controls/deletion; active L1 build retained.

[Cleanup audit](../../results/docs-cleanup-u-completed-loss-scope-report-20261010.tar.gz); [CSV](cleanup-u-completed-loss-scope-report.csv).
