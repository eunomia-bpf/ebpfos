# Agent Workspaces W2: component view

Coordinator 2026-11-28 05:47/05:53Z selects this case after Redis. Reuse the unpublished namei_ext workload/trace at commit 623fcce634; all eBPFOS numbers are new. The source 5.51us/62.64us comparison is reference only. Images, kernel, Native, compiler, site checker and benchmark settings remain frozen. Only this component uses the existing producer; ordinary/site reports do not gate trusted publication.

The component extends the retained lookup_fast HIDE with ws REDIRECT and iterate_dir HIDE. The component owns one target path in uc_aw_target; userspace supplies no kernel address. Before workers start, warm the branch directory, set uc_aw_command.command=1, and stat its awbranch basename to capture dentry/mount references under ref-walk. command returns to zero on capture. Redirect returns a referenced target and moves the nameidata mount/parent to its target. Between epochs, workers join before re-capture replaces/releases the old pin. After final workers join, command=2 plus an ordinary lookup releases the pin before entry restoration and map/program close. This bounded ordered cleanup is not a general abrupt-kill lifetime proof. The fixed HIDE name remains deleted.txt, matching the prior trace; it is a workload view, not a claim of complete access-control mediation for unlink/rename/O_CREAT|EXCL or inherited FDs.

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
