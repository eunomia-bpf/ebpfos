# PLT proof of concept, 2026-11-04

Per-task versions work in the tested entry, thread and overlayfs cases. They do **not** meet the combined cost, memory and compatibility requirements. **Recommendation: do not replace the current routes with this PoC.** Keep the default-off option for this experiment.

This report applies the coordinator's replacement criteria. “Pass” means the stated finite check passed; it does not prove behavior for every Linux entry or workload. Final CSV criterion rows use conditions starting with `final_`; earlier rows retain individual measurements and diagnostics.

**Mechanism and corrections.** Kernel commit `1891ea03e9496adcbdf9d227d85d8cb2728ef8a9` adds one default-off `CONFIG_EBPFOS_PLT` option, extending existing entry links, text transactions, binding decisions, code packs and retirement. No second loader or rule engine was added. Only entries with live nondefault bindings get selectors. Stubs preserve ENDBR, use only r10/r11, make no frame, check interrupt/softirq and PF_KTHREAD context, then compare version tokens and use rel32 jumps. The original implementation is the fallback. Production emission has no function-name cases.

The u32 token identifies an interned **composite of selected function bindings**, rather than an independent per-function ordinal. New composites can regenerate stubs and can duplicate the same body in a function's selector. Task choice lives in data, but the ID-to-body mapping is encoded in text: this is not GOT-only rebinding.

One field did not suffice in this implementation: a shared-binding pointer and pending flag remain. Fork copies the token and retains the binding; a post-publication hook catches children missed by a rule scan. `task_work_add(TWA_RESUME)` supplies notification, but its callback only frees notification storage. Linux can drain task work inside a syscall, so the existing `resume_user_mode_work` tail publishes the binding. PLT uses upstream `x64_sys_call` and disables PTVIEW/AUTOBIND. The option-off routes remain available.

**Setup.** The small AOTDEMO-based image retains startup AOT and the real unchanged `ovl_fsync` component. Its original body keeps the existing trusted verdict after ordinary verifier rejection; changed errno/scalar bodies verify normally. This is not a whole-image build or a whole-Linux verification claim.

Stock v7.1.8 is commit `25c76bea853d0db65b51fb4697a47cbfd9e35e76`; see [stock-build.json](../../usecases/uc1-specialized/stock-build.json). Matched timing images use O2 and Clang/LLD 18.1.3: `/workspaces/uc1-inputs/stock-build/arch/x86/boot/bzImage` and `/workspaces/plt-inputs/timing/{current,plt}/aot.bzImage`. Working patches/captures are retained; a clean eBPFOS source snapshot is not claimed.

The shared host reports AMD EPYC 7R12, x86-64 and 16 available CPUs. Matched cost matrices, held tests and process/file tests share host boot ID `c0563a71-0de8-48b4-ac17-c576bc815757`. KVM guests have 2 GiB and 4 CPUs; held tests use5 so four busy callers cannot starve the controller. Paired guests use `-cpu host,pcid=off,la57=off` and `pti=off` for the current route. PCID-on, five-level paging and PREEMPT_RT were not exercised.

Each matched matrix boots stock/current/PLT five times in alternating orders. No-rule qualification has 330 samples and dispatch qualification3,280 samples, each with1,000,000 iterations. Fork samples include fork, child's first getpid/exit and parent's wait4. Updates have 32 switch and 32 rollback operations per version count per boot, plus held stress. **A million update operations per case was not measured.** Stock native calls provide a lower-bound control; stock has no version selection.

F1's five-pair functional matrix uses earlier Os images, separately from O2 costs. O2 current and PLT also pass the original container control. Workspace OOM at 08:13 UTC interrupted preparation; frozen inputs survived, and matched timing ran after recovery. This lane did not restart the Workspace.

**Final numbered verdicts.**

| Number | Verdict | Evidence and limit |
|---|---|---|
| F1 | pass | Five current/PLT boot pairs, original phases/errno/shared PFNs/lower inode/retained descriptors/teardown;100 million checked calls. |
| F2 | pass | Five boots, four threads, two different versions,1 million strict calls/thread/boot;20 million calls, zero wrong versions. |
| F3 | pass, bounded stress | Live-load and tightened held tests pass; first-return switch/rollback checks and old-ID retirement pass. No deterministic in-stub suspension, allocator-free timestamp or million-update stress. |
| F4 | pass | Five boots,1 million softirq and 1 million kernel-thread calls/boot;10 million default calls with matching context counters. |
| C1 | miss | Time medians fall within stock's boot-median ranges; retired instructions exceed stock by 0.308% and 1.235%. Counting-window/noise limits prevent causal attribution. |
| C2 | miss, literal requirement | Single-version/unrelated probe entries have identical24 bytes and zero added dispatch instructions. But `copy_process` gains `ebpfos_task_rule_started(p)` even without a rule, contradicting zero added instructions in *any* unrelated function. |
| C3 | miss | Unselected counted overhead is11/15/39 instructions at 2/4/16 versions; selected-last10/14/38. Four/sixteen-version paths also exceed 3 ns. |
| C4 | pass for direct dispatch; IBT not measured | Generated selectors add zero indirect branches. Host has no IBT feature; an IBT-active boot/F1 was not measured. Preserving ENDBR alone is not that test. |
| C5 | miss | Paired median switch API ratios2.265–2.725x current. Rollback medians are below 2x, with one4-version paired outlier above 2x. Update instructions not measured. |
| M1 | miss |13 declared task-state bytes and temporary task-work storage; no task slab-size growth in these images. JIT allocation splits a direct-map PMD. Full allocated page-table-page totals not measured. |
| M2 | pass, emitted bytes |77/103/259 bytes at 2/4/16 versions;13 bytes per extra live composite case. Allocated only for multi-version entries, with asynchronous retirement; allocator/shared metadata additional. |
| L1 | pass |29 outside-core/JIT changed lines:27 additions/2 deletions, individually listed in [linux-lines.csv](linux-lines.csv). Removable inventory below; nothing removed. |
| L2 | pass, focused validation | Default off; old backend retained. Off-mode O2 boots and passes original container/matched current-route checks. Exhaustive equivalence and complete-image byte identity not claimed. |
| S1 | pass, bounded demonstration | Existing operations route selects process-at-open plus actual file-object hash, with task number0; limits and cost below. Operator judges story fit. |
| S2 | pass, source report only | All25 targets classified below and in [contexts.csv](contexts.csv). Dynamic frequencies/request propagation not measured. Queued-work-default promise separately misses. |
| Compatibility.ftrace | miss | Same accepted filter gives100 unpatched events and 0 stubbed events in every held boot. |
| Compatibility.kprobe | not measured | Matched image lacks CONFIG_KPROBES. |
| Compatibility.stack | pass |20 IPI snapshots unwind held BPF bodies through native command/ioctl/syscall; the frameless tail-jump stub is not a frame. |
| Compatibility.generator | pass, reported | Generic header284 lines; `plt_generate`72 lines including allocation/reference work. Generated machine code is unverified. |

The queued-work-default promise is a **miss** as a general guarantee. PF_IO_WORKER/PF_USER_WORKER are not PF_KTHREAD; ordinary user-task task_work can also retain a selected token. The small image disables io_uring, so those cases were not dynamically measured. F4 establishes only its two tested contexts. Excluding worker flags and clearing inherited worker bindings would be a partial fix; arbitrary user-task queued callbacks also need an execution-boundary rule. No speculative fix was forced.

**Functional evidence.**

| F1 phase | Container A errno | Container B errno |
|---|---:|---:|
| Before selection | 0 | 0 |
| Select B | 0 | 11 |
| Select A | 11 | 11 |
| Roll B back | 11 | 0 |
| Restore A | 0 | 0 |

Within each boot, lower page frames and inode/device match across containers and phases; mount/PID/network namespaces stay distinct. Workers open once and retain descriptors/mappings. Exact per-boot identities are extracted into the CSV. Raw: `results/plt-poc-2026-11-04/functional-pairs/{1..5}-{current,plt}/scope-aot`.

Four-thread results are `thread-preflight-scalar/task-entries` and `thread-boots/{2..5}/task-entries`. Besides 20 million strict calls, they record 89,786,721 live-load calls,320 updates and zero errors. The original generation acknowledgement follows an ordinary syscall; held tests strengthen next-return observation.

`held-update-retirement-final/{1..5}/task-entries` contains320 rounds/1,280 held calls. Half update/rollback with the link still attached, release callers, then immediately check their first subsequent target call. Half drop the old link/body FD while four callers are inside the old body, publish a replacement or leave default, then release them. Gates must show entered=1,left=0,expired=0 before release; timeout exits unconditionally mark expiry. No expiry or wrong version occurred. Inspection FDs close promptly; only ENOENT means an ID disappeared.

Old IDs survive held callers and disappear after return. Task/scope leases participate in retention, so this does not isolate the stack scanner, suspend a PC inside a stub, or measure physical free time. Source retirement keeps existing reliable stack/RCU checks. Exact post-release observation intervals are in the CSV; medians are roughly 0.49–0.93s by operation. `publish_ns` includes assertion logging and is not C5 timing.

Provisional weaker-gate results remain in `held-retirement-boots`. Map-ownership, MAY_GOTO encoding and CSV-format failures are retained and excluded. These were fixture repairs. Component state is read through normal BPF lookup; Linux's per-thread comm interface releases a stock bounded inline poll without a callback graph.

**C1 no-rule costs.** Median [min,max] of five per-boot medians. Every sample has one million calls or complete fork/first-getpid/exit/wait protocols.

| Case | Route | ns/iteration | Retired instructions/iteration |
|---|---|---:|---:|
| null_syscall | stock | 57.866 [57.629, 68.790] | 187.360 [187.331, 188.706] |
| null_syscall | current | 58.763 [55.522, 89.658] | 160.623 [160.288, 162.979] |
| null_syscall | plt | 58.365 [57.481, 70.359] | 187.936 [187.342, 188.260] |
| fork_first_syscall | stock | 38661.625 [36092.593, 41340.573] | 116868.813 [116639.213, 120621.081] |
| fork_first_syscall | current | 39627.407 [38689.902, 52833.818] | 121693.583 [120990.876, 124236.177] |
| fork_first_syscall | plt | 39842.060 [37738.784, 47157.245] | 118312.171 [116670.182, 120774.735] |

Both PLT time medians fall within stock's boot-median ranges; not all samples do. All five paired fork times are slower (paired median +4.561%, range +1.75–14.07%). Range membership does not establish unchanged speed. Primary instruction ratios use the ratio of route medians: +0.307630% null and +1.235024% fork, missing 0.1%. Paired null ratios instead give +0.056849%; the statistic was not switched to make C1 pass.

Guest vPMU is available. No-rule counts sum kernel-only CPU-wide counters on all four guest CPUs; dispatch uses the calling task. Counters are nonzero, error-free and running==enabled. These checks do not align counting windows with timers: sequential enable/disable includes kernel work outside the loop, and interrupt work remains. No-rule summed-enabled/elapsed ratios are 4.00011–4.76856. The numerical C1 miss therefore does not identify a causal PLT instruction penalty. Earlier BTF-retaining and ASLR-varying diagnostics are preserved and excluded.

The fixed controller disables ASLR and enters no-rule measurement before BTF parsing. All 15 layouts match: virtual683/resident367/data99 pages. The same four CPU-wide perf FDs exist in each process; a fork does not create a per-child perf event.

**C1 text differences and C2.** Every executable section differs from stock, including layout/relocation changes. [text-sections.csv](text-sections.csv) records section sizes; `.text` is 11,525,144/11,924,904/11,904,328 bytes for stock/current/PLT. Complete literal differences, including every changed instruction line, are retained in `results/plt-poc-2026-11-04/text-differences/stock-plt-all-executable-text.diff.gz` and its stock-current counterpart. Three full disassemblies and per-probe disassemblies are beside them. These are not all semantic new instructions.

[probe-bytes.csv](probe-bytes.csv) shows the single-version target and unrelated entry have the same 24 bytes in all images. No selector is installed at steady state for a single-version entry. The literal universal C2 requirement also covers lifecycle code: `kernel/fork.c` adds `ebpfos_task_rule_started(p)` to `copy_process`, and existing fork/resume integration remains. Overall C2 therefore misses despite zero added dispatch instructions in the measured controls.

| Unrelated control | ns/call | Retired instructions/call |
|---|---:|---:|
| stock, no rule | 2.414 [2.283, 2.778] | 19.050 [19.032, 19.062] |
| current, no rule | 2.730 [2.704, 2.744] | 19.046 [19.044, 19.054] |
| plt, no rule | 2.419 [2.378, 7.314] | 19.053 [19.022, 19.129] |

**C3 dispatch overhead.** Selected controls directly link the **same BPF program FD/body**; unselected controls use the original body. Subtract cell medians within each boot, then report median [min,max] across five differences. Eight million-call samples per cell. Total versions include the original. Alternatives remain live in 1/3/15 parked single-thread processes; serial first resolution fixes compare order.

| Versions | Task path | Added ns/call | Added retired instructions/call | Counted added instructions |
|---:|---|---:|---:|---:|
| 2 | unselected | 2.488 [-0.231, 2.873] | 11.035 [10.608, 11.061] | 11 |
| 2 | selected_first | 2.115 [2.074, 11.556] | 10.040 [10.034, 11.569] | 10 |
| 4 | unselected | 3.253 [2.466, 7.636] | 15.056 [15.033, 15.325] | 15 |
| 4 | selected_first | 2.127 [1.743, 6.560] | 10.042 [10.029, 10.067] | 10 |
| 4 | selected_last | 2.520 [-0.150, 3.028] | 14.040 [13.944, 14.088] | 14 |
| 16 | unselected | 6.479 [6.124, 7.842] | 39.095 [39.087, 39.219] | 39 |
| 16 | selected_first | 2.057 [1.600, 2.106] | 10.034 [10.025, 10.039] | 10 |
| 16 | selected_last | 6.083 [5.013, 21.862] | 38.085 [38.059, 38.271] | 38 |

First-selected counts exactly 10 added instructions; PMU deltas near 10.04 include measurement/interrupt work. Other paths structurally exceed 10. Sixteen-version unselected/last-selected medians exceed 6 ns. These are live **composite cases**; combinations can grow a selector beyond its distinct-body count.

Current view-route tight-call instruction deltas are near zero, roughly -0.074 to +0.025 per call. Shared-host drift is visible in unrelated controls. Small negative deltas and large tails do not establish a speedup. This control does not measure interrupt/CR3 cost or general Linux workload speed. One immediate restored snapshot retains a retiring selector with token0; it is excluded as a no-stub baseline.

**C5 API comparison.** Median [min,max] of five per-boot medians; ratios are median [min,max] of five paired ratios. Each boot has 32 switch and 32 rollback operations per version count.

| Versions/operation | Current ns | PLT ns | PLT/current paired ratio |
|---|---:|---:|---:|
| 2/switch | 800.0 [770.0, 970.0] | 2180.0 [2110.0, 2200.0] | 2.725 [2.196, 2.740] |
| 2/rollback | 800.0 [790.0, 1040.0] | 970.0 [960.0, 1030.0] | 1.212 [0.923, 1.266] |
| 4/switch | 870.0 [860.0, 910.0] | 2300.0 [2295.0, 2920.0] | 2.659 [2.527, 3.244] |
| 4/rollback | 885.5 [860.0, 965.0] | 1120.0 [1080.0, 2385.0] | 1.259 [1.161, 2.497] |
| 16/switch | 1475.0 [1415.0, 1490.0] | 3295.0 [3210.0, 3710.0] | 2.265 [2.154, 2.515] |
| 16/rollback | 1540.0 [1445.0, 1590.0] | 2205.0 [2015.0, 2566.0] | 1.427 [1.312, 1.614] |

Every switch pair misses 2x. Rollback medians pass, but one 4-version pair reaches 2.497x. Settlement through parent checks/child IPC has switch ratios 0.883/0.984/1.124 and rollback 0.923/1.033/1.121. Broader settlement does not cancel the API-round-trip miss. Update retired instructions and million-operation update stress were not measured.

AOTDEMO's 233.5/536.1 ms select and 1.4/0.8 ms rollback/restore include owner loading, verification and shutdown; they are not bare BPF_LINK_UPDATE latency. Full container intervals remain in the original/paired functional extracts. Held-test `publish_ns` includes assertion I/O and is not another C5 measurement.

**M1/M2 memory and mapping observations.**

| State | Stock | Current route | PLT |
|---|---:|---:|---:|
| sizeof(task_struct), bytes | 2432 | 2432 | 2432 |
| sizeof(mm_struct), bytes | 1216 | 1280 | 1216 |
| Private task binding allocation, no rule | 0 | 4096 | 0 |
| Declared selector task fields | 0 | syscall-table pointer plus old state | token4 + shared pointer8 + pending1 |
| Per-process selector state beyond stock | 0 | mm state plus private tables | 0 |
| No-rule direct-map 4 KiB/2 MiB leaves | 3552/1017 | 3552/1017 | 3552/1017 |
| Main kernel text 2 MiB leaves | 5 | 5 | 5 |
| Main kernel text tail 4 KiB leaves | 254 | 352 | 347 |

Task fields occupy 13 declared bytes (17 including their alignment hole); matched task slab size does not grow because existing padding absorbs them. A pending task-work notification additionally requests 16 bytes per notified task. No-rule PLT creates no private binding/notification, but lifecycle checks remain. Selected tasks share interned bindings rather than owning syscall tables.

PLT makes no per-task table or private per-mm page-table copy. Nevertheless, after normal JIT body/stub allocation **both current and PLT** change direct-map leaves to 4064/1016: a 2 MiB PMD becomes512 4 KiB leaves and persists after detach. This misses M1 literally. The experiment does not isolate body allocation from stub allocation. Main text keeps five huge leaves; larger tail counts reflect larger images rather than an observed huge-text split. The PLT probe's target mapping retains its 2 MiB leaf and original PFN; current views split/change it.

The probe walks hardware CR3 mappings for main text, the target and the first4 GiB direct-map extent covering this2 GiB guest. It is not a complete Linux page-table dump or a count of all allocated page-table pages. The `private_root` column means CR3 differs from `mm->pgd`; it is **not** a private-view detector (current views replace `mm->pgd`). Full PTE-page totals are not measured; no “zero extra page tables” claim follows from that column.

The existing shared task-view request still embeds an NR_syscalls table (about 3.8 KiB per shared request/view), even in PLT. Total selected global metadata is not measured. Eliminating per-task copies does not eliminate all legacy table storage.

[stubs.csv](stubs.csv) records 40 live code dumps. For this non-RT build, emitted bytes are `64+13*N`, N=live nondefault composite cases: 77/103/259 bytes at 2/4/16 total versions. Extra case cost is13 bytes. Source and raw disassembly use direct branches only. Native/no-rule entries remain identical in all15 matched snapshots. Pack alignment, binary headers, image/scope/lease metadata and retained generations are extra, not included in emitted bytes. Retiring stubs can remain after the last selection until quiescence.

**L1/L2 Linux changes.** Incremental production change is 29 changed lines outside `kernel/bpf`, `kernel/ebpfos` and JIT: 27 additions plus2 deletions. [linux-lines.csv](linux-lines.csv) lists each literal line, including declarations and preprocessor lines.

| File | Additions | Deletions |
|---|---:|---:|
| arch/x86/entry/syscall_64.c | 1 | 1 |
| include/linux/bpf_entry.h | 7 | 0 |
| include/linux/bpf_kernel_rule.h | 4 | 0 |
| include/linux/ebpfos_task_rule.h | 7 | 0 |
| include/linux/sched.h | 4 | 0 |
| init/init_task.c | 1 | 1 |
| kernel/fork.c | 3 | 0 |

The option-off code keeps the existing conditional backend, task table, initializer and syscall route. Focused off-mode O2 container and matched current checks pass. This preserves other lanes' route rather than removing its code. Headers and the new started hook are conditional. No design/paper document was changed.

Conservative potential removal counts are in [removable-hooks.csv](removable-hooks.csv): alternative.c 15, nmi.c 7, pgtable.c 2, kthread.c 9, sched/core.c 12, softirq.c 5, syscall_64.c 5, sched.h 1, init_task.c 3, mmu.h 3 and mmu_context.h 3 =65 outside-core lines; two original upstream lines would be restored. Inside excluded core, legacy rule_tasks.c backend 118 and ptview.c477 bring this minimum to 660 current lines. The generated472 resolver stubs originate in the old rule_tasks.c backend. Common patching, object/file handoff and shared lifecycle infrastructure remain. **Nothing was removed.**

**S1 process and file together.** Five boots use the existing operations-only rule/link and an immutable clone of `ovl_file_operations` with only fsync populated. The ordinary verified replacement returns -EAGAIN. The predicate is parent task ID plus stable hash parity of the actual opened `struct file`. In this single-threaded controller TID equals PID; this is not a TGID-wide multithread-process predicate or a pathname/inode policy.

Two simultaneously retained descriptors of the same overlay file get different versions exactly as their object hashes predict. Their inode/device stay equal, selected table/method pointers differ, and task number remains0. Another process retains fresh opens until one has hash parity that would select in the parent, then proves its descriptor remains default. Its inherited selected descriptor stays selected. After rule detach retained descriptors keep their version, fresh opens default, and closing them restores baseline program/link/map IDs. Raw: `process-file-conjunction-boots/{1..5}/process-file`.

Earlier `process-file-boots` results are retained as diagnostic: their child fresh-open control did not require parent-selectable hash parity. The final matrix strengthens that discriminator.

This is the pre-existing owner-handoff route running in a PLT build, not a new per-file capability of the task-number stub. It needs the file's binding reference/f_op: sizeof(file) grows from 160 to 168 bytes versus stock, an8-byte pointer per open file. One shared map requests at least1568 bytes: struct512 + table272 + user image272 +32 field descriptors/pointers at 16 bytes each. The loaded program reports 27 total JIT bytes (wrapper/subprograms included where applicable). Slab rounding, program/code-lease metadata and total allocator cost are not measured. No per-process copy is needed.

The original f_op indirect call remains; no per-call rule or task-token check is added. Decision cost is paid at open; open-time ns were not measured. A cached callback goes directly to its selected body, bypassing the PLT context guard: do not generalize F4 to this object-bound route. Process selection is captured at creation and survives FD transfer. The operator must judge whether these semantics fit the paper's request/file/process story.

| S1 fsync case | ns/call | Retired instructions/call |
|---|---:|---:|
| no_rule | 70.769 [66.964, 73.754] | 259.125 [258.945, 259.342] |
| rule_file_unselected | 69.700 [66.052, 114.689] | 259.063 [258.905, 261.038] |
| rule_file_selected | 66.584 [64.302, 70.367] | 210.925 [210.881, 211.232] |
| other_process_fresh | 71.929 [67.828, 89.368] | 259.283 [259.007, 259.589] |
| other_process_inherited_selected | 69.398 [65.015, 140.062] | 211.043 [210.922, 213.203] |
| retained_after_detach | 66.949 [64.696, 77.482] | 211.036 [210.956, 211.271] |
| fresh_after_detach | 67.924 [67.162, 72.489] | 259.063 [258.987, 259.347] |

S1 has 105 samples, each one million checked calls: three samples/case/boot, seven cases, five boots. Values are medians [min,max] of five boot medians. CPU3-wide kernel PMU counts are nonzero/error-free with running==enabled, but windows include overhead outside timers. Selected -EAGAIN does less work: absolute costs are **not a causal f_op dispatch penalty**.

**S2 request and queued contexts.** Source caller classification, not dynamic attribution. Sleeping preserves task identity; async I/O names do not necessarily mean worker execution. Downstream completion is separate from invocation of the target itself. Frequencies and request propagation were not measured; no percentage of paper benefit follows.

| Target | Ordinary request path | Queued/other path and limit |
|---|---|---|
| vfs_read | read/pread requesting task | io_uring normally uses read_iter and bypasses this wrapper. Device completions are downstream; kernel_read is a different entry. |
| vfs_write | write/pwrite requesting task | io_uring normally uses write_iter and bypasses this wrapper. Writeback completion is downstream; kernel_write is a different entry. |
| ksys_read | read syscall requesting task | io_uring bypasses this syscall wrapper. No request context needs propagation to execute this wrapper. |
| ksys_write | write syscall requesting task | io_uring bypasses this syscall wrapper. Delayed writeback does not re-enter this wrapper. |
| rw_verify_area | synchronous I/O requesting task | also used on I/O issue paths that can run in io_uring workers. The target runs in the issuing caller; data I/O can complete later. |
| vfs_fstatat | stat/lstat/fstatat requesting task | io_uring statx uses the separate statx path. Queued statx does not use this wrapper. |
| vfs_statx | stat-family/statx requesting task | io_uring statx can execute in its worker. Worker execution needs explicit request selection propagation, which this PoC omits. |
| cp_new_stat | stat-family requesting task copying to userspace | io_uring statx uses a different result format/copy path. Sleeping earlier in stat does not turn this copy into a queued callback. |
| vfs_getattr | local stat requesting task | also io_uring statx workers and nfsd server threads. Mixed callers; a network request served by nfsd is already worker context. |
| page_cache_sync_ra | read/fault requesting task | also readers executing in io_uring or kernel workers. Readahead policy runs inline; submitted I/O completion is separate. |
| page_cache_async_ra | read/fault requesting task | also readers executing in io_uring or kernel workers. Async in this name describes ahead-of-demand I/O, not workqueue execution of this function. |
| page_cache_ra_order | readahead caller task | inherits context from the readahead caller, including workers. I/O submission may queue work; this policy function itself is an ordinary direct call. |
| filemap_read | buffered-read requesting task | also io_uring workers and kernel/server readers. The loop can wait for pages and resume in the same task; completion callbacks are separate. |
| filemap_get_pages | read/splice requesting task | also read/splice callers already running in workers. A page wait retains the caller; it does not move this frame to a completion worker. |
| generic_file_read_iter | read_iter requesting task | also io_uring workers and kernel readers. Buffered and direct I/O have separate later completion paths. |
| ext4_file_read_iter | ext4 read_iter requesting task | also io_uring workers and kernel readers. The frontend selects the read path before downstream I/O completes. |
| anon_pipe_read | pipe reader task | can also be issued by an async I/O worker. A blocked reader resumes in its own task; the writer does not execute this reader frame. |
| anon_pipe_write | pipe writer task | can also be issued by an async I/O worker. Waking a reader is separate from the writer function execution. |
| unix_stream_sendmsg | sendmsg requesting task | also async send workers or kernel socket clients. Receiver wakeups and packet handling are downstream work. |
| tcp_sendmsg | socket sender task | also async send workers or kernel socket clients. TCP output/ACK processing may run later elsewhere; this entry is the send frontend. |
| tcp_recvmsg | socket receiver task | also async receive workers or kernel socket clients. Packet receive softirq is a different entry; a blocking recv resumes in its reader task. |
| futex_wake | futex wake requesting task | io_uring wake issues from its submission context, potentially a worker. The woken task does not continue the waker frame. |
| futex_wait | waiting syscall task, including restart | io_uring async wait uses futex queue setup and callbacks rather than this blocking wrapper. Sleeping preserves the same task selection; the async wait path is a different target. |
| balance_dirty_pages | task dirtying pages, usually the buffered writer | a kernel/async worker may itself dirty pages. Background flusher work is separate; the selected writer throttle executes before/while waiting. |
| folio_mark_accessed | read/fault/GUP requesting task | also kernel/background callers such as KSM and filesystem workers. Mixed contexts; no single request identity follows from the folio pointer. |

Source locations and full qualifications are in [contexts.csv](contexts.csv). PF_KTHREAD defaults cover ordinary workqueues/server threads through a PLT selector; PF_IO_WORKER/PF_USER_WORKER and user task_work retain the defaulting gap. S1 object-owned callbacks have separate retained-owner semantics.

**Compatibility.** The same accepted ftrace filter/tracer and 100 calls use fresh buffers. Every native control records 100 events; every stubbed entry records zero. This is a coexistence miss, not a tracing-setup failure. Reservation/bypass of the fentry site explains the lost events; no fix was forced.

All 20 interrupted worker stacks contain `bpf_prog_..._l6_plt_target`, native `command`, ioctl and syscall frames. The frameless jump is not a frame. CONFIG_KPROBES is off. CONFIG_X86_KERNEL_IBT is on but host IBT is absent: ENDBR and direct-branch bytes were inspected; active-IBT boot/F1 were not measured. The unverified x86 header is 284 physical lines, with 72 in `plt_generate`. Existing ABI/link checks do not verify emitted machine code.

**Reproduction and evidence.** [config.json](config.json) records frozen images, commands and exclusions. The existing runtime interfaces are used. With recorded prepared inputs, examples are:

```sh
EBPFOS_KERNEL_RULE_INPUTS=/workspaces/plt-inputs/retire EBPFOS_PLT_HELD=1 \
  python -m pytest --guest --kernel-image=/workspaces/plt-inputs/timing/plt/aot.bzImage \
  --guest-results=results/plt-repeat-held -q \
  runtime/tests/test_kernel_rule_kvm.py::test_task_entry_versions

EBPFOS_PLT_FILE_INPUTS=/workspaces/plt-inputs/file \
EBPFOS_AOTDEMO_INPUTS=/workspaces/plt-inputs/function-inputs \
EBPFOS_AOTDEMO_BTF=/workspaces/plt-inputs/timing/plt/aot.vmlinux \
  python -m pytest --guest --kernel-image=/workspaces/plt-inputs/timing/plt/aot.bzImage \
  --guest-results=results/plt-repeat-file -q \
  runtime/tests/test_image_canary_kvm.py::test_per_scope_versions_on_aot_image
```

No-rule raw data: `no-rule-pairs-fixed`; dispatch: `dispatch-indexed-pairs`; text differences: `text-differences`; build/config captures: `timing-build`. All are under `results/plt-poc-2026-11-04`. Summarizers remain in the bounded `/workspaces/plt-inputs` inputs. Aggregation is boot medians, within-boot same-body differences for C3, and paired ratios for C5, with ranges explicitly shown. CPU-wide counts include interval overhead; small shared-host time differences are noise. Retained failed/diagnostic runs are excluded by their recorded reason.

Production code stayed behind the one option. This step only adds/extends existing test controllers, read-only fixture observations and reporting. Design documents and current routes were not changed. Completed scratch is removed; inputs remain below 15 GiB. No foreign scratch or dirty edits were removed.

**Conclusion and remaining work.** Do not replace the current routes on this result. The mechanism demonstrates thread-local function versions and avoids per-task syscall-table/private-view copies, but has no demonstrated universal speed or memory win. Current view dispatch has almost no tight-call overhead; its interrupt and mapping costs are a different tradeoff.

The misses are **C1**, literal **C2**, **C3**, **C5**, **M1**, **ftrace coexistence**, and the general **queued-work-default guarantee**. Unmeasured items include active IBT, kprobes, full page-table-page totals/dump, million-update stress/update instructions, precise allocator-free time, total selected metadata, open-time rule cost and dynamic queued-context frequencies.

Before replacement, the operator would need to choose acceptable branch/binding semantics, reduce task/transient/global state, define request and file ownership across queued work/FD transfer, restore tracing compatibility, and qualify that design on the missing configurations with aligned cost accounting. None of those decisions is inferred or implemented here.

PoC done
