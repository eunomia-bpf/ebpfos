# More ordinary functions execute; no new policy benefit is inferred

The339-entry cohort includes100 functions outside kernel/sched;86 of those
have fixed-window hits. Filesystem examples include dput, atime_needs_update,
inode_update_time and set_dumpable; memory examples include
mmap_read_lock_maybe_expand, vm_stat_account and pcpu_block_update. The ordinary
memory predicate used by the existing agent proposal remains installed, but
all bodies in this experiment are unchanged RT source versions.
[Every non-scheduler entry and its counts](linked-coverage-ordinary.csv).
This is a non-scheduler inventory, not proof that every function lacks an
extension hook or is suitable for a policy experiment.

No scheduler policy is changed. The existing full-C ordinary-memory proposal's
live-switch benefit, default-locked zero-hit control, larger-pool regressions
and retained-VMA/ENOMEM recovery limitation remain in their original analyses.
[Prior measured benefit](catalog-memory-analysis.md),
[resource/state counterexample](catalog-state-analysis.md).
This new context image is different: those cost numbers cannot be transplanted
onto this 339-entry cohort, and no changed-policy benefit is measured here.

Fifty-five of 57 entries new to EV's measured cohort have fixed-window hits;
the selected filesystem and memory paths now offer observed ordinary-code
candidates for future improvements. The five tty entries execute only outside
fixed command windows, and truncate_setsize has no recorded call; neither
gets a new workload-benefit claim. Positive entry counts alone establish no
functional improvement, whole-subsystem execution or recovered live state.

Raw: `results/ev-eval-20261017-38/`. [Runner](../linked_coverage_run.py),
[reader](../linked_coverage_report.py). Two real four-vCPU/2-GiB KVM boots,
Linux 7.1.8 build 6, boot SHA256
`9fee8d4a292ca8470fcab2b457ee99ba1284dcf529291308cddbedd06c4e8b8d`;
actual before/after TSC readbacks, no cross-CPU synchronization proof.
The RT context image/kernel 82e05fed7 and its 8,459 native interfaces are reused;
this differs from EV35–37's retained catalog image. Clang 18.1.3 builds the
C++ evaluation controller and BPF v3 manager/counter; GCC 13.3.0 builds the
unchanged C OS benchmark. Replacement bodies are RT's existing BPF v4 objects,
in two independent loaded copies, with its frozen source/authority/libbpf.
The inherited 2,048-subprogram ceiling differs from upstream 256; verifier
semantics and the million-instruction budget stay unchanged. No source
policy, kernel/product-runtime/verifier/JIT/authority change or whole-image
batch. The rest of Linux stays native under the declared boundary.
