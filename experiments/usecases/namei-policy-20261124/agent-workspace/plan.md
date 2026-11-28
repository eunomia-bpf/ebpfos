# Agent Workspaces W2: component view

Coordinator 2026-11-28 05:47/05:53Z selects this case after Redis. Reuse the unpublished namei_ext workload/trace at commit 623fcce634; all eBPFOS numbers are new. The source 5.51us/62.64us comparison is reference only. Images, kernel, Native, compiler, site checker and benchmark settings remain frozen. Only this component uses the existing producer; ordinary/site reports do not gate trusted publication.

The component extends the retained lookup_fast HIDE with ws REDIRECT and iterate_dir HIDE. The component owns one target path in uc_aw_target; userspace supplies no kernel address. Before workers start, open the selected branch O_PATH|O_DIRECTORY, set uc_aw_command=(1,FD), and perform one lookup. The component uses fget_raw, path_get and fput to pin the directory path in its own map; the command returns to zero on capture. Every capture/release first leaves RCU-walk before path_put. Redirect returns a referenced target and moves the nameidata mount/parent to its target. Between epochs, workers join before re-capture replaces/releases the old pin. After final workers join, command=2 plus an ordinary lookup releases the pin before entry restoration and map/program close. This bounded ordered cleanup is not a general abrupt-kill lifetime proof. The fixed HIDE name remains deleted.txt, matching the prior trace; it is a workload view, not a claim of complete access-control mediation for unlink/rename/O_CREAT|EXCL or inherited FDs.

Directory filtering wraps the existing actor in a stack-local dir_context for the synchronous iterate_shared call, propagating position and retaining original permission, fsnotify, locking and file-position operations. It owns no retained callback. Compile lookup_fast and iterate_dir concurrently as one component through the retained producer adapter. No image compilation or new admission gate.

Measurement protocol written before any new timed run: same lower contents, operation stream and oracle for stock/no view, eBPFOS view, retained feature-equivalent FUSE, and mount namespace plus OverlayFS (redirect_dir where applicable). Reuse the AgentFS-derived lifecycle stream and per-operation stat/open/access/readdir/exec oracles from 623fcce634, retaining setup/teardown, lifecycle p50/p99, operation p50/p99 and throughput. Record original harness hashes and adapt only its policy registration/publication interface; the source trace is not an eBPFOS execution receipt. Same-process two concurrent threads demonstrate hidden and visible views using cgroup.threads and the existing task scope, with an oracle per operation. Also retain the namespace alternative rather than claiming it impossible: kernel/kernel/fork.c check_unshare_flags permits CLONE_NEWNS without CLONE_THREAD, unshare_fs copies fs_struct, and ksys_unshare installs a new nsproxy. Sharing an initial mount namespace is not proof that every thread must retain it.

Real unchanged build/test: reuse libbpf and its original workload disk; no new build disk. Five eBPFOS-view/FUSE pairs, fixed alternating order as retained cohort protocol. Primary difference is candidate task time minus FUSE task time; KEEP iff the median of the five paired differences is negative, otherwise withdraw. Record all pair values, host load/runqueue, service p99 and byte/integrity results; no all-five, magnitude, quiet-host or statistical-significance gate. One cohort only unless a named bug. This rule is recorded now, before any timing. The build runs through the view against identical lower/branch trees, not an empty view or host/guest mix.

## Current baseline availability

The frozen tree build/.config says CONFIG_NAMESPACES=y, CONFIG_USER_NS=y, CONFIG_OVERLAY_FS=y, but # CONFIG_FUSE_FS is not set. Overlay redirect_dir/metacopy defaults are off; actual allowed mount options will be recorded. CONFIG_MODULES=y alone does not provide a matching FUSE module. Do not rebuild a kernel/image, substitute a host FUSE timing, or invent FUSE measurements. Continue component production and unaffected oracles; the requested FUSE comparison has this concrete prerequisite outstanding.

## Closest work (retained search, not a new literature claim)

Source: 623fcce634 docs/review/详细讨论/02-namei_ext-深度研究-撞车检索-对抗性审查-研究方向.md. This table summarizes that search; it does not claim new verification of its external references.

| Neighbour | What is already provided | Boundary for this experiment |
| --- | --- | --- |
| mount namespace + OverlayFS redirect_dir/metacopy | Native lower data, union view and writable branch | Measure as a real baseline; do not claim per-thread namespaces impossible |
| reflink / git worktree | Writable workspace fanout with native reads | Include setup/space semantics; repo prohibition on additional worktrees means use the permitted namespace/overlay alternative |
| DeltaBox / DeltaFS | Agent fork/checkpoint/rollback and broader state capture | This component does not compete for fork/rollback coverage |
| YoloFS / AgentFS | Agent filesystem safety, staging and transaction/undo | Reuse lifecycle trace; no claim that a read/path view supplies transactions |
| FUSE-BPF / ExtFUSE | BPF at lookup/readdir or FUSE metadata boundary | In-kernel name rewriting itself is prior work; no generic novelty claim |
| SandFS | Programmable filesystem operation parameters | Do not equate mode/flag rewriting with this exact target selection |
| sk_lookup / cache_ext | Scoped kernel policy/selection examples | Neighbours for the mechanism, not workspace feature-equivalent timing baselines |

## First implementation executions and named corrections

2190 producer succeeded (two entries). 2191 ordinary/site replay completed with r1 retained objects; its original config used an unrecognized verifier_log_bytes key, so the actual replay argv retained its normal default buffer. Preserve that fact, not a claim that the requested 288MiB was used. r2 uses the existing log_bytes key, with retain_live_log.

2192 guest ended controller1, despite parent job success. Actual trusted2/verified0 and publication/restoration2/2/errors0; fixture creation failed at deleted.txt because image-link places the child in its selected scope before main. No oracle rows ran, no performance result. Named driver correction: move the fixture thread to stock before creating any files. Named source correction: command2 could path_put from RCU-walk; require the existing try_to_unlazy transition before control operations. Target registration now consumes an O_PATH directory FD, matching the retained harness interface and removing the special-basename bootstrap requirement. The guest /proc/filesystems lists overlay/ext4 but no FUSE, confirming the frozen baseline limitation. r1 raw is retained; these functional corrections authorize its specific oracle continuation, not a timing rerun.

## Same-process result and frozen implementation boundary

2196/r2 ran all 131 rows: captures2/releases1 passed, stock64 passed, view64 failed with Native main/header, visible deleted.txt and unfiltered readdir. No worker exception. Actual trusted2/verified0 and pub/rest2/2/errors0; controller1. This is a failed capability result, not acceptance or a performance run.

The frozen .config has EBPFOS_AUTOBIND=y and EBPFOS_PLT=n. kernel/kernel/ebpfos/kernel_rule.c ebpfos_rule_bind_view calls ebpfos_ptview_bind; ptview.c:314 selects current->mm, changes mm->pgd and mm->context.ptview, and flushes the mm TLB. Cgroup migration marks the task for resolution, but does not give two CLONE_VM threads separate page tables. The source explains the observed failure as shared-mm view replacement; a per-task policy selection is not evidence of concurrent per-thread text mappings. Do not change the frozen kernel or claim this demonstration works. Continue the requested ordinary process-scoped view with the same r2 package, recording this as a distinct scope/oracle, not a retry of timed data. Same-process capability remains unmet.

## Independent-process scope result

2198 reuses the unchanged producer2193/r2 package, explicit --mode process. Two concurrent worker processes per epoch run the same 32-observation stream against the same logical path, one in view and one in stock. All 131 rows pass (2 target captures, 64 view observations, 64 stock observations, 1 target release), errors0; controller0, trusted2/verified0, publication/restoration2/2/errors0. main/header, stat ENOENT and readdir hiding match each branch in the view; stock sees Native contents/deleted.txt in both epochs. This supports process-scoped behavior only; it does not erase the failed same-process result or constitute the full retained AgentFS trace/build/FUSE performance comparison. Full raw and per-operation observations are in process-oracles-2198.

r2 ordinary/site reports: original lookup_fast and iterate_dir verified; candidate lookup_fast -13 pointer_provenance PC35 and iterate_dir -22 global_linkage PC13, logs untruncated. Existing site review2197 reports lookup1failure/95pending and iterate1failure/35pending. These remain visible report-only outcomes; actual functional execution is explicitly trusted, not verified-safe. No further kernel, compiler, checker, image or timing settings were changed.
