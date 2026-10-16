# Twelve more scheduler functions linked in place

**Scheduler225/827 (+12);267 total bindings together.** Core88/331,
fair21/87, rt5/42, deadline16/76. [All23 files](files.csv),
[all827 originals](rest-results/functions.csv). No scheduler file is complete.

Raw: `results/sch-native-link-20261016-01/`. Combine P's frozen native machine
bodies with the existing RT cold linker, using the ordinary native image linker.
The guest registers7,369 native IDs; the CPU-instance getters are now available.
Rebind255 residents to fresh BTF and preserve them all. No native kernel body,
verifier or budget changes. [Baseline analysis](baseline.md),
[baseline arms](baseline-arms.csv).

Replay every compiled, unresolved scheduler original:565, in core/fair/RT/
deadline order, then remaining files by source size. [Per-file replay](replay.csv).
154 emit checked entry candidates;12 newly admit and link. There are still
49 compiler failures,411 preparation refusals and142 guest load refusals.
[Complete accounting](coverage.csv), [preparation refusals](preparation-refusals.csv),
[raw verifier tails](load-refusals.csv). These disjoint categories account for
all827 originals, including the213 previously linked scheduler functions.

Core adds ttwu_queue_wakelist, resched_cpu and call_function_single_prep_ipi.
Fair adds __update_idle_core, choose_idle_cpu, need_active_balance,
print_cfs_stats and update_curr_fair. Deadline adds dl_task_needs_bw_move.
The remaining files add call_cpuidle (idle), dl_task_check_affinity (syscalls)
and sugov_is_governor (cpufreq_schedutil). RT adds none.
[Core evidence](core-results/analysis.md), [policy evidence](policy-results/analysis.md),
[remaining-file arms](rest-results/arms.csv). The last three new originals
verify after43,89 and13 processed instructions, respectively.

Nine owned four-vCPU/2GB KVM boots cover a separate native oracle and positive/
forced-failure switching at255,258,264 and267 bindings. The final two arms
admit/link267, preserve264 residents and restore267 with zero cold-link or
controller errors. Seventy-five final-wave candidates refuse loading; prior
waves retain their own refusals. Positive workloads pass, injected failures
fail as intended, and every recorded entry-byte observation matches.
[Final entry bytes](rest-results/entry-bytes.csv).
This establishes bindings and bounded workload behavior. Individual source
hits, return/state equivalence and per-call costs remain unmeasured.
Linux7.1.8 build6, LLVM/Clang/LLD18.1.3, BPFv4; the historical2,048-subprogram
cap is unchanged.

P/RT retain pointer-result entry contracts and unavailable/non-attachable native
entries. P retains source/native ABI and old storage-layout reconciliation
obligations. U/V retain loaded-object trust, source-derived cyclic pointer-write
authority, container/cpumask bounds and faithful padding writes. SC retains
typed callback arguments and code references stored in kernel data. For example,
switched_to_rt stores push_rt_tasks into a native callback field: merely making
that BPF subprogram static would not establish a callable native C entry or
publication lifetime. No such shortcut is used. Empty verifier logs stay empty;
loader errno alone is not labeled a verifier cause.

`current-functions.json.gz` retains267 stable ELF/field-table/final-IR triples
for `execution-image/{vmlinux,bzImage}`. `inputs.zip` retains565 exact inputs
and154 emitted triples. `compiler.zip` contains the frozen committed C++ source
snapshot, actual tools, native linker object and definitions; `orchestration.zip`
contains orchestration and runtime binaries. Both producer images are retained
compressed. Archive readback passes. Setup failures and the corrected source
snapshot/plugin path are retained; none receives admission credit.

After the verified result was pushed in `ef19bc937`, the sole owned SCH build
tree was removed. All267 handoff triples and the execution image remain present;
zero SCH build trees remain. [Retirement](retirement.csv). Borrowed P/RT builds
are untouched. File-path counts do not claim reclaimed filesystem bytes.
