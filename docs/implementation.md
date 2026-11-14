# Current implementation work

The [generated function table](function-status.md) owns receipt-backed results.
This file records current assignments and next work.
The [design index](design/README.md), [formal design](../formal/design.md)
and [AGENTS.md](../AGENTS.md) retain their authority.

Earlier assignments and outcomes are retained in [implementation history](history/implementation-2026-11-03.md) and the owning experiment reports.

## Current acceptance

A means the configured compiled corpus loads/exports in real KVM. B means the
resulting AOT image boots and matches the same native workloads. Source or
composition completion alone passes neither check.

Current A/B verdicts, full-configuration execution, verified shares, runtime,
replacement/rollback, scoped versions and performance come from the
[generated function table](function-status.md). Regenerate with
`python3 -m tools.eval function-table`; do not hand-write verdicts here.
Historical reports retain their original cohorts; Native49/AOT51 remains the
canonical rung1 record. An absent imported receipt does not revoke that history.

The old WK prepared-image tiers and init pilots remain historical populations.
Do not combine their counts with the configured source ladder. Coverage is
published by the existing measurement path, not estimated from these statuses.

## Work actually continuing

| Work | Owner / status | Remaining acceptance |
|---|---|---|
| Live caller corruption, then per-file specialization | USECASE | Generic displacement repair and isolated release replay pass twice in KVM; internal loops now stay out of external-caller scanning, with focused KVM proof next ([evidence](../experiments/usecases/uc1-specialized/live-crash/analysis.md)). Coordinator 2026-11-12 10:50: CONFIGS enables production file-path features and builds the file systems configuration before the network configuration. Run headroom there, bind versions per file through object scope, and compare against that configuration's own Native base; every other file in the selected process must remain correct. |
| A3d: configured source ladder | IMAGE / RUNG2 | Share UNITS extraction/cache and keep each matching native oracle; later-rung preparation is not acceptance. Results come from the [generated table](function-status.md). |
| Runtime component publication | LINK; MEASURE owns numbers | Continue the sole matching runtime composition and inline-holder closure. Keep the operator-authorized unlocked continuation and shared Source concurrency. Results come from the [generated table](function-status.md). LIVE owns AOT live replacement. |
| AOT live replacement | LIVE | Complete matching publication and rollback; results come from the [generated table](function-status.md). [Input scope and history](../experiments/aot/liveaot/current-rungs/analysis.md). |
| Native ABI and call-boundary work | VERIFIER / current compiler owners | Continue from current source/compiler failures and [call-boundary inputs](../archive/experiments/verifier-call-boundary/config.json). Additional checks follow the standalone verifier integration state in [AGENTS.md](../AGENTS.md). |
| Verification investigations | VERIFIED / isolation configuration; VERIFIER / standalone verifier work | VERIFIED owns complete retained-object reverification, final-diagnostic refusal classes and generic global-address type recovery. Keep added checks in [verifier/](../verifier/README.md). Production acceptance and measured shares come from the generated function table. |
| Inline-assembly KOperation semantics | KOPS / isolation configuration | Rank the existing template/opcode partitions, implement opcode semantics in native-sequence proof lowering, prove each complete family in KVM, then confirm through VERIFIED's full census. |
| M1 / staged measurement | MEASURE | Maintain the [receipt-generated table](function-status.md). Publish REPRO's first rung1 run at or after `d5ace3408f` through `tools.eval measure`, with commit-tagged six numbers and failure classes, then add later rungs. Historical measurements use old rules and remain separate. Do not wait for LINK or LIVE. [Historical rung4 measurement](../experiments/measure/rungs/04-isolation/2026-11-04-02/analysis.md). |
| M5 / performance | PERF | Run matched-cohort studies; the [generated table](function-status.md) records the function check. [Rung1 study and limits](../experiments/perf/2026-11-02-rung1/analysis.md). |
| Fresh-source reproduction | REPRO | Continue the existing source-rebuild run and retain its matching A/B receipts; [attempts and limits](../archive/experiments/aot/a3d/repro/analysis.md). |
| Central validation | TEST runs real function checks | Run the documented checks; the runner writes receipts and refreshes the [generated table](function-status.md). TESTCUT owns host-unit cleanup. Reuse active producer runs and retained input restoration instructions. |

Job PIDs, partial batch failures and source/profile handovers belong in the
live rung table and raw status receipts, rather than accumulating in this
schedule. Input paths already recorded in running recipes remain in place.

## Remaining mechanism backlog

These are remaining mechanism or model obligations. Additional verification checks follow the standalone integration boundary in [AGENTS.md](../AGENTS.md).

| Items | Unclosed work; not a claim that a second job is running |
|---|---|
| C5 | Native symbol/export/binding classes identified in current compiler and image outputs |
| L5 | General owner discovery, pointer indirections, live population/lifetime admission and complete type intake; [takeover report](../experiments/v-linking/lnk-takeover/analysis.md) |
| L9 | Mutable holders, preinitialized deferred inheritance and complete graph reclamation; [mapping limits](../experiments/v-linking/l9/mapping/analysis.md) |
| Standalone verifier contracts | Additional argument, provider, field and context checks remain outside the production pipeline under [verifier/](../verifier/README.md), following the operator's current instruction. |
| F8 | Formal context/source-effect obligations and correspondence to the standalone verifier; integration follows the current operator instruction. |

Use the [README build/test path](../README.md#build-and-test) and
[function-check documentation](testing.md#function-checks). A focused control,
a successful process launch or a saved receipt cannot replace the complete
current-cohort result.

## Code ownership (2026-11-14)

The operator, 2026-11-14 (through the kprog coordinator, for all research projects): "明确记录, 以后建议每个 lane 负责一部分代码. 所有 research 都生效". Each lane owns one part of the code, so its work rarely touches another lane's part and the lanes do not wait for each other. A change in another lane's part goes to that lane as an exact patch or sentence in its resume-msg.md, or is agreed in the Workspace's coordination.md first. Two lanes that keep changing the same part are merged into one.

| Lane | Workspace | Owns |
|---|---|---|
| VERIFIED | will (verify) | the verifier in kernel/kernel/bpf (all but the KOperation parts) and verifier budgets; verification and census tools in tools/aot (verifier_diagnostics, the verify-only census and subset targets); experiments/verifier/ |
| KOPS | will (verify) | the KOperation semantics and descriptors in the kernel; tools/aot/native_sequence.py and the native-sequence lowering; runtime/tests/fixtures/inlineasm*; experiments/verifier/*/kops/ |
| CORE | phobos-vt (configurations) | the build pipeline and its locks (experiments/edit-loop/, tools/aot/tree.mk, tools/aot/build.py, link.py, export.py, place_sections.py); tools/jobs and tools/kvm_guest; the live transaction and composition runtime; experiments/usecases/component-composition/; experiments/correctness/ |
| PERF | phobos-vt (configurations) | the compiler and code generation (tools/componentizer, the LLVM BPF backend patches) and the x86 JIT (kernel/arch/x86/net); performance measurements |
| CONFIGS | phobos-vt (configurations) | configs/ and the per-configuration build fixes; the measurement command and experiments/measure/ (runs.csv and per-definition tables of every configuration) |
| USECASE | phobos-vt (configurations) | experiments/usecases/uc1-specialized/ and the specialization tooling it uses |
| Coordinator | both | docs/design.md, docs/design/, formal/design.md, docs/user-instruction.md, docs/implementation.md, docs/paper/ |

## Case studies with large applications (2026-11-14)

Operator: "大型应用也跑一下, nginx redis 数据库, 要安排进去, 是不是 case study 需要? 比如说跑一半的时候换啥, 按照文件/请求/进程等等...". All on the isolation configuration in phobos-vt, on the first booting image; each compares against the same configuration's Native and keeps its raw data.
- Prerequisite (CORE): nginx, redis and SQLite plus PostgreSQL (or the largest database that builds statically) and their load generators (wrk, redis-benchmark or memtier, pgbench or a SQLite benchmark) in the guest's user space, built once and kept with the base.
- CS1 nginx, per process (CORE): static files under wrk; mid-run, a new version of a network-path component (the TCP send path or sendfile) is published for nginx's cgroup only and later rolled back, while redis on the same machine keeps the old version. Measured: failed requests (must be zero), throughput and p99 before, during and after, switch and rollback time, and that redis never executes the new version.
- CS2 redis, per process and per request (USECASE with CORE): a specialized kernel function on redis's hot path (epoll wait or the socket receive path) published mid-run under load; the per-process gain against the same configuration's Native, zero errors, rollback.
- CS3 database, per file (USECASE): a version of the write and fsync path that applies only to the database's own files, swapped mid-run during the benchmark; integrity check after the switch (SQLite integrity_check, PostgreSQL checksums or pg_amcheck), other files on the same file system unaffected.
- CS4 agent (CORE): an agent process rewrites a kernel function for its own scope while nginx and redis keep running.
- PERF: the steady-state overhead of nginx, redis and the database on the compiled image against Native, ten alternating pairs each.

## Case studies, revised to the OSDI/SOSP pattern (2026-11-14, supersedes the list above)

Operator: "这些符合 osdi / sosp 的吗? 下载几个论文看看别人的写法, 你也自己想想? 不要做无意义的实验了". Read: Theseus (OSDI'20) section 7.1, live evolution case studies each chosen for a historical need (IPC changes that forced reboots, a scheduler without built-in support, a real Ethernet driver bug), with a per-stage time breakdown and downtime; cache_ext (SOSP'25) section 5, questions Q1 custom policies on real applications against Linux and MGLRU, Q2 co-located cgroups with tailored policies against one global policy (+49.8% and +79.4%), Q3 overhead. A swap without a reason is a mechanism demo, not a case study. Each case below answers one question only per-scope live versions of unmodified Linux can answer, on real applications, against stock Linux and the existing mechanism:
- Q1, a real fix deployed live per container (CORE): pick a real upstream Linux fix after 7.1.8 in a function on nginx's or redis's path; publish it to one container as a canary while the workload runs, then to all; measure failed requests (zero), p99 timeline across the switch, per-stage switch time; compare with livepatch (one global version) and reboot.
- Q2, co-located applications with tailored versions of one component (USECASE): redis (memtier or YCSB) and a database (LevelDB or PostgreSQL with YCSB) in two cgroups; each gets its own agent-written version of the same component (page-cache or readahead policy, or a scheduler path); report each against stock, and show that either version applied globally helps one and hurts the other.
- Q3, per-file specialization in a real database (USECASE): a per-file readahead or writeback version for the database files only (the 11-13 fio result for a per-file readahead policy was 0.27x latency on the selected file); YCSB throughput and p99 against stock; other files on the same file system unchanged; integrity checked.
- Q4, an agent changing its own kernel (CORE): an agent-written version that helps the agent's own workload; a faulty agent version is refused by the verifier or stays inside the agent's scope while nginx and redis keep running.
- Q5, steady-state overhead (PERF): nginx, redis and the database on the compiled image against Native, ten pairs each.

## Chosen case-study direction: real-time and general-purpose processes on one kernel (2026-11-14)

Operator, on the coordinator's list of needs: "实时进程和通用进程跑在同一台机器上（机器人、工业控制、汽车）... 这个我很喜欢!! 记住". The need: a control process needs real-time kernel behavior while the other processes need a general-purpose kernel; today that takes a co-kernel (Xenomai) or a hypervisor partition, with two kernels and two driver sets, or a PREEMPT_RT kernel that changes behavior for every process. With eBPFOS the control process runs a real-time composition and the others a general-purpose one, on one Linux, sharing the rest. Next: the coordinator checks the facts and feasibility (which kernel paths a real-time composition changes, how shared objects and locks stay correct across the two compositions) before any lane is assigned; the evaluation compares against PREEMPT_RT and a co-kernel on latency of the control loop under general load and on general throughput.

## Case studies, story report version 3 numbering (2026-11-14 18:40 UTC, supersedes the Q1-Q5 list above)

The operator, about 11:00 UTC (recorded as "13:30Z" in docs/user-instruction.md, whose 11-14 stamps run 2.5 h late): "问题是你说的还是把某样东西换了一下." / "不应该从原有的功能出发想改进版本吧?" / "应该从真实的需求出发思考啥做不到的, 我不要你这几个例子". The case studies are those of docs/tmp/story/project-story-report.md version 3 (9e8588c325, section 6); messages and commits use its numbers. The 17:56 audit found the lanes still on the Q list; this section realigns them.

- Q5 (steady-state overhead) is the report's evaluation question Q2: done by PERF on the repaired isolation image, ten pairs (nginx 1.164x throughput cost and 1.016x p99, Redis SET 1.045x and GET 1.047x, SQLite 1.034x).
- Q1 (an upstream mm/filemap fix per container) stops: the fix sits on the page cache every process shares, so a per-process version is a level-3 difference that neither isolates nor fixes the race, and the race does not occur in a measurement.
- Q2 and Q3 fold into CS4; Q4 is CS3.

Mechanism first (CORE, approved 18:40): per-object version selection is published through ebpfos_operations_for_object and a cold write of the selected table into the owner's pointer cell, as socket_bind_operations already does for sockets (CORE's design, coordination.md, 11-14 afternoon). Objects in order: the super_block (super_operations) and address_space (address_space_operations) of one ext4 mount, then file/VMA vm_ops. A replaced table is retired only after a grace period, as the switching rules of docs/design.md require. This replaces CORE's 11-12 brief.

- CS1 (CORE, after the mechanism): one container's ext4 mount runs ext4 code from a later Linux release (the 7.2 fast-commit rework or the 7.4 buffered iomap, both in the kernel submodule's fetched history), bound per mount, while another mount keeps the stock version; PostgreSQL (pgbench) and RocksDB (db_bench) on the mount, nginx on the other; switched mid-run and rolled back; integrity by pg_amcheck. Baselines inside the one kernel version: the same image's stock ext4 mount at the same time and the Native base; the upstream release numbers are cited as reference only, since a second kernel version is excluded by the highest-priority rule.
- CS2 (PERF): live upgrade of the virtio-net driver under nginx (keep-alive connections) and Redis replication, and of virtio-blk under PostgreSQL, per device, with ring and device state carried by the transaction runtime (CORE owns that runtime: agree the interface in coordination.md). Measured: dropped connections (zero expected), pause, throughput dip, rollback.
- CS4 (USECASE): use case 1. First find, on the Native kernel, a per-file or per-process policy with at least 10% better p99 or throughput for the target database and no harm to its peer (the sparse readaround candidate makes LevelDB p99 about 20x worse on Native, and the 0.27x fio number came from another setup); no AOT run for this case before that. Then per-object publication through CORE's mechanism.
- CS3 (agent rewriting its own kernel): USECASE after CS4.
- CS5 (same-machine canary), CS6 (preemption behaviour) and CS7 (real time) wait: CS6 needs the PostgreSQL regression reproduced first, CS7 a bare-metal latency measurement.

## Case studies the operator approved come first (2026-11-14 21:05 UTC, supersedes the 18:40 assignment)

Operator: "case study 先做我审批通过的, 为啥现在 7 个? 上一版 5个不是更好吗?" / "不要随便改". The report is back at version 2 (five case studies); version 3 and its two added case studies (ext4 per mount, live driver upgrade) are withdrawn, and nothing in the case-study list changes without the operator's word. Approved by the operator's own words, in this order:
- Real-time and general-purpose processes on one machine ("这个我很喜欢!! 记住"): PERF, starting with a feasibility measurement of a real control loop under real load (the 11:58 audit's facts on the preemption model hold and are reported to the operator).
- An agent changing its own kernel ("允许 agent 进程自己安全的修改自己的内核代码", "这个本来就是我说的"): CORE, after the per-object publication mechanism.
- Large applications switched mid-run per file, request or process ("大型应用也跑一下, nginx redis 数据库, 要安排进去 ... 比如说跑一半的时候换啥, 按照文件/请求/进程等等"), with use case 1 ("对每个 request / 每个文件和进程的组合定义特定的内核 function, 性能改进"): USECASE, with CORE's per-object publication mechanism (approved 18:40, needed for per-file and per-request switching).
The other case studies of version 2 wait for the operator's word.
