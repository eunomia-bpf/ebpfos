# Canonical BusyBox round notes

Earlier context moved from the measurement STATUS file. The result rows remain in `experiments/m2-busybox-set/STATUS.md`.

The second round's first missing-BTF retry was invalidated when a shared bound-pairs input was regenerated: 71 cases failed before codegen. `btf-retry-stable/` reran the same 82 functions with a frozen copy, emitted 80 BPF objects and verified six, and is the retry selected in `btf-merged/`.

The `c8bd1c71` row combines U `c6daca5b` section conventions and P `c8bd1c71` MC lifting, which landed during the preceding long run. Same-revision two-function KVM control without sections compiled `_raw_read_lock` and `get_fs_type` (2/2; 0 verifier admissions); with sections both stopped at BPF codegen (`results/m2-lifter-attribution-20261003/`, last round's `work/{5056,13456}/`). The section option stays opt-in. Preflight still stops 676 functions before either new pass can act.

The `74a0f8c9` row groups the P/U changes that landed while the prior round ran. Versus the best 260/100 round it loses three BPF objects (`_raw_read_lock`, `get_fs_type`, `uprobe_munmap`) and no verifier admissions; `pcpu_alloc_area` moved from pointer rejection to verifier timeout. P's later bit-count fix `0475aab6` and subsequent opcode commits are not in this pinned pass snapshot.

The `49efde9a` round also includes P's bit-count lowering `0475aab6` and CPUID recipe `480fb2b3` at its pinned pass revision. Compared with the prior full round, `___d_drop`, `__d_rehash`, and `d_make_persistent` gain BPF objects but then fail external BTF resolution; no admission is gained or lost.

U's feature-aware section pass restores BPF codegen for `_raw_read_lock`, `get_fs_type`, and `uprobe_munmap`, while `___d_drop`, `__d_rehash`, and `d_make_persistent` fall back to unmapped x86 operations; the compiled total stays 260. `__hrtimer_setup` is the one new stock-verifier admission. This pass revision also contains Q's `02c6bcc7` typed descriptor work, whose new kernel descriptors are absent from the pinned matching image.

The `2c5f6c7c` round includes P's `acecafcb` immediate-move/NOT and `2c5f6c7c` per-CPU changes and Q's PUSHF64/CR3 recipe commits. The matching image predates Q's new descriptors. No function changed codegen or admission; `set_next_task_idle` moved from `verifier_pointer_type` to `verifier_invalid_access`. The first attempt hit a concurrent shared libbpf build collision; resume overwrote its failed build log. The same pinned run completed all guest batches, and two concurrent lock-test builds succeeded (`results/m2-canonical-new-pq-20261003/build-lock-{1,2}.log`).

P's new CMPXCHG lowering in `ad788e7a` has no codegen or admission change on this pinned image. Only `update_rq_clock` changes first-failure class (`verifier_pointer_type` to `libbpf_load_failed`).

The first `c56afd5f` run (`results/m2-canonical-u-c56a-20261003`) undercounted a successful `irq_fpu_usable` load after a clocksource printk split its RC line; it also saw a non-reproduced LLVM DWARF crash for `down_read_trylock`. The corrected full KVM rerun in the STATUS row has exactly the same per-function codegen, admission, and first-failure outcomes as `f119bb67`.
