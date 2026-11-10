# Experiments for the paper's two stories

Set by the coordinator on 2026-11-03, on the operator's direction: "我觉得需要这两个故事, 不要改动故事. 你去按照我定的方案写完, 并且去设计比较好的实验."

The paper tells two stories, in the operator's words:

- **Per-process kernels:** "对每个 request / 每个文件和进程的组合定义特定的内核 function, 性能改进".
- **An agent changing its own kernel:** "允许 agent 进程自己安全的修改自己的内核代码". Admission catches bugs, not malice.

The operator, 2026-11-09: the main line is the original story in docs/user-instruction.md lines 9-29 ("把整个 OS 变成动态可组合可替换的, 把整个 OS 都替换成 eBPF", processes running different operating systems that share a part). The two stories above are use cases in its evaluation. Whole-image coverage and component-level composition are the claim itself.

The pass criteria below are the coordinator's, not the operator's. A result that misses one is still reported.

## Why the earlier experiments did not answer the stories

- Fixing one scalar argument in one function removes little work (UC1), so it could not beat stock.
- Constant-returning getters are safe but useless (UC2).
- Every hot or policy-bearing function is trusted today, including `vfs_read`, `filemap_read`, `page_cache_sync_ra` and `tcp_sendmsg`. On rung 2 only a few policy leaves verify, such as `tcp_slow_start`, `tcp_cong_avoid_ai` and `round_pipe_size`.
- Native and AOT images both set `CONFIG_EBPFOS=y`, so native-versus-AOT comparisons hide what our own kernel changes cost against stock Linux.

## Experiments

| # | Question | Method | Baselines | Pass criterion | Owner |
|---|---|---|---|---|---|
| E1 | What does our support code cost against stock? | Microbenchmarks (null syscall, fork plus first syscall, stat, read) and the application set on three kernels | Stock v7.1.8 O2 LTO; same source with `CONFIG_EBPFOS=y`; AOT | Each gap is attributed to support code or to AOT code | CODEGEN |
| E2 | Does a whole-path specialized version beat stock, per file? | Specialize the whole private call chain of a read or stat path, not one function: known `f_op` devirtualized, unused LSM and fsnotify branches removed under recorded assumptions, inlining across the chain. Generic transform, retired when an assumption changes. Workloads: hot-cache reads, SQLite and RocksDB cached reads, `git status`, `find` | Stock O2 | Faster than stock on a real workload, in most paired boots | CODEGEN |
| E3 | Does per-process PGO beat any single global kernel? | Two real tenants at once, such as a static web server and a key-value store. Each view is built with its own profile. Same source, so this is level 1 in the design and needs no assumptions | Stock; global PGO for tenant A; global PGO for tenant B; BOLT if available | Each tenant does better than under the other tenant's global profile, and neither loses against stock | CODEGEN, after E2 |
| E4 | Does a different policy per file or request pay off? | Change a function with no existing hook or knob for one file or connection, such as readahead (`page_cache_sync_ra`, `page_cache_async_ra`) under a cold random or strided workload. Count I/Os as well as time, because counts resist host noise | Stock; `posix_fadvise` and existing sysctls where they apply | A gain the existing knobs cannot reach | CODEGEN, after E2 |
| E5 | Can selection really work per process, per file and per request together? | One workload with all three granularities active: cgroup rule, per-open-file operations table, per-socket table. Measure selection cost and that peers are unaffected | Same image with no rule | Peers unchanged; cost reported per granularity | LIVE, after the full transaction |
| C1 | Can a whole component be replaced and composed per process? | One boot, two long-running unmodified applications, each with its own composition of file-system, network, driver and scheduling components, sharing the rest and the same objects; repeated independent publication and rollback under load; deferred work and blocked operations outstanding across switches; descriptors passed between processes | Same image, one composition | The claim fails if versions only change tunables or remove code, components need handwritten wrappers, objects are duplicated, applications restart, changes become global, or deferred work runs an inconsistent composition | COMPOSE |
| E6 (dropped by the operator, 2026-11-09) | Does admission separate bugs from fixes in real Linux code? | Replay the 103 fix pairs at each landed mechanism, on current main, by bug kind | The 2026-11-03 baseline | Post-fix admitted rises; at least one pre-fix version refused because of its defect | ADMIT |
| E7 | Can a real agent improve its own workload by changing kernel code? | Give a coding agent a real workload and a goal. It reads the source, proposes C changes, and each goes through compile, verifier, effects check and scoped publish. Record proposals, refusals with causes, gains, time to first gain, and rollback after a regression. Never ask for harmful code; bad proposals are only those that occur naturally | Tuned stock knobs; a `sched_ext` or `struct_ops` hook where one exists | A measured gain from a function that has no hook, with a verified body | ADMIT, after targets verify |
| E8 | What does an agent's churn cost its neighbours? | Peer tenant p50 and p99 while another tenant switches and rolls back thousands of times, because text patching interrupts every CPU | Same peer with no churn | Output errors zero; peer latency cost reported | LIVE |
| E9 | Is the barrier model right? | Replay the 250-function sample and the target list on current main, each time mechanisms land, at most every two hours. Compare with the sample's predicted mechanism sets. Report predicted-and-passed, predicted-but-failed, and passed-unpredicted | The sample's `conditional_required_mechanisms` | Most predicted functions pass; each miss gets a named new barrier | VPOINTER |

## E2, measured 2026-11-11: it does not pass

E2 asked whether a whole-path specialized version beats stock, per file. The
chain was generated, admitted and published, and measured on real KVM boots:
`experiments/usecases/uc1-specialized/codegen/e2-whole-chain/`, headline report
`headline.md`.

| | Ratio |
|---|---:|
| Specialized / matched stock, elapsed, ten pinned pairs | 1.0483 [1.0462, 1.0502] |
| The same, twenty-five unpinned pairs | 1.0512 [1.0151, 1.1501] |
| Specialized / its own generic arm, ten pinned pairs | 0.9507 [0.9443, 0.9540] |
| Specialized / ordinary `-O2` stock | 1.1028 [1.1013, 1.1994] |

**The pass criterion is missed: stock was faster in every one of the
thirty-five pairs.** The margin is 7.6 ns per call against stock's 156.9, and
2.7 ns of it is the entry windows; with those free the ratio would still be
1.0312 (`headroom.md`), so the body itself has to get about 3% cheaper. The transform works -- the same chain without the
constant-field substitution is 4.9% slower again -- but the image it runs in
costs more than the transform saves.

The gap is attributed, at instruction level, in the same directory:

- four `pt_regs` window checks per replaced entry, 2.7 ns of the read path's
  18.8 ns gap (`cost-analysis.md`);
- BPF register spilling, since the backend has eleven registers against
  x86-64's sixteen: 101 extra stack stores across the chain the entry's own
  source-origin record names, the largest in `iov_iter_zero` (+16) and
  `vfs_read` (+14) (`chain-spills.md`);
- for fork additionally address formation, 53 RIP-relative operands becoming 0
  (`bodygrowth.md`).

Excluded with evidence: the frame pointer (`frames.md`), the optimization
level, which is already `optsize` (`os-probe.md`), and the image's doubled
`.text` size, which this six-function chain cannot feel (`footprint.md`).

Two scope results also belong to E2 and to E5, both measured: a peer outside
the selected cgroup keeps the original path, and a selected process reading a
file on another file system gets that handle served by the substituted body,
so its reads return zero bytes -- the substitution is keyed by the process, and
the recorded assumption must name every file the process can reach
(`selection-analysis.md`, `perfile-analysis.md`).

The bodies are `trusted`, not verified: the ordinary verifier refuses them
with `unreachable insn`, -22, in every boot. Performance and verification are
separate results and only the first is measured here.

## Target functions

The verifier work goes vertically as well as by class, so that both stories have verified bodies to use. A changed version needs its own body verified and contracts for what it calls.

`vfs_read`, `vfs_write`, `ksys_read`, `ksys_write`, `rw_verify_area`, `vfs_fstatat`, `vfs_statx`, `cp_new_stat`, `vfs_getattr`, `page_cache_sync_ra`, `page_cache_async_ra`, `page_cache_ra_order`, `filemap_read`, `filemap_get_pages`, `generic_file_read_iter`, `ext4_file_read_iter`, `anon_pipe_read`, `anon_pipe_write`, `unix_stream_sendmsg`, `tcp_sendmsg`, `tcp_recvmsg`, `futex_wake`, `futex_wait`, `balance_dirty_pages`, `folio_mark_accessed`.

This list selects what to look at first. It selects no rule: a repair still covers all instances ("Every mechanism applies to all instances at once"), and no function gets an annotation or exception.

## Measurement conditions

Timing runs need a quiet machine, which the shared Workspace is not. Final timing runs either on a second machine or in a window with the lanes stopped. Until then, report paired ratios, I/O counts and retired instructions, and treat small differences as noise. The baseline for every performance claim is stock Linux, not our native build.
