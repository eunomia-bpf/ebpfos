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

Current owners and tasks: the Code ownership table below and docs/coordinator-todo.md. The lane table before 2026-11-14 (IMAGE/RUNG2, LINK, LIVE, VERIFIER, MEASURE, REPRO, TEST) and the case-study lane assignments the 2026-11-14 21:05 section replaced are in archive/history/2026-11-15-implementation-superseded.md.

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

2026-11-22 current will assignment: VERIFY is the one continuing lane for
standalone composition and load/unload obligation reporting under `verifier/`.
KOPS is stopped; USECASE on phobos-vt runs the real packages and measurements.
The [manual interface and handoff](../verifier/tools/componentizer/effects/loader.md)
does not change the image pipeline or the formal design.

The operator, 2026-11-14 (through the kprog coordinator, for all research projects): "明确记录, 以后建议每个 lane 负责一部分代码. 所有 research 都生效". Each lane owns one part of the code, so its work rarely touches another lane's part and the lanes do not wait for each other. A change in another lane's part goes to that lane as an exact patch or sentence in its resume-msg.md, or is agreed in the Workspace's coordination.md first. Two lanes that keep changing the same part are merged into one.

| Lane | Workspace | Owns |
|---|---|---|
| VERIFIED | will (verify) | the verifier in kernel/kernel/bpf (all but the KOperation parts) and verifier budgets; verification and census tools in tools/aot (verifier_diagnostics, the verify-only census and subset targets); experiments/verifier/ |
| KOPS | will (verify) | the KOperation semantics and descriptors in the kernel; tools/aot/native_sequence.py and the native-sequence lowering; runtime/tests/fixtures/inlineasm*; experiments/verifier/*/kops/ |
| CORE | phobos-vt (configurations) | the build pipeline and its locks (experiments/edit-loop/, tools/aot/tree.mk, tools/aot/build.py, link.py, export.py, place_sections.py); tools/jobs and tools/kvm_guest; the live transaction and composition runtime; experiments/usecases/component-composition/; experiments/correctness/ |
| PERF | phobos-vt (configurations) | the compiler and code generation (tools/componentizer, the LLVM BPF backend patches) and the x86 JIT (kernel/arch/x86/net); performance measurements |
| CONFIGS | phobos-vt (configurations) | configs/ and the per-configuration build fixes; the measurement command and experiments/measure/ (runs.csv and per-definition tables of every configuration). The measurement's own steps are the command's: the live transaction is `tools.eval live`, and the rung build and live window are `tools.aot.tree` steps behind tree.mk's `rung-build` and `live-in-window` targets |
| USECASE | phobos-vt (configurations) | experiments/usecases/uc1-specialized/ and the specialization tooling it uses |
| Coordinator | both | docs/design.md, docs/design/, formal/design.md, docs/user-instruction.md, docs/implementation.md, docs/paper/ |

## Case studies the operator approved come first (2026-11-14 21:05 UTC, supersedes the 18:40 assignment)

Operator: "case study 先做我审批通过的, 为啥现在 7 个? 上一版 5个不是更好吗?" / "不要随便改". The report is back at version 2 (five case studies); version 3 and its two added case studies (ext4 per mount, live driver upgrade) are withdrawn, and nothing in the case-study list changes without the operator's word. Approved by the operator's own words, in this order:
- Real-time and general-purpose processes on one machine ("这个我很喜欢!! 记住"): PERF, starting with a feasibility measurement of a real control loop under real load (the 11:58 audit's facts on the preemption model hold and are reported to the operator).
- An agent changing its own kernel ("允许 agent 进程自己安全的修改自己的内核代码", "这个本来就是我说的"): CORE, after the per-object publication mechanism.
- Large applications switched mid-run per file, request or process ("大型应用也跑一下, nginx redis 数据库, 要安排进去 ... 比如说跑一半的时候换啥, 按照文件/请求/进程等等"), with use case 1 ("对每个 request / 每个文件和进程的组合定义特定的内核 function, 性能改进"): USECASE, with CORE's per-object publication mechanism (approved 18:40, needed for per-file and per-request switching).
The other case studies of version 2 wait for the operator's word.
USECASE11-28 RQ2连续流完成：上游2317/2320/2326完整0，单boot14×30s/12不同记录(14候选，18–20一版本)，11/12至少一text入口、4/12全部已产出text入口实发，非完整patch率；19trusted0verified/4最终目标，回滚detach0，200179PG事务失败0/8000键字节连接0错。修复流2324/trial1795892528945381511及2325/2332/2333完整0：79commit103函数、81窗口/405应用行，34/79至少一text实发、32/79全部已产出text实发、31/79全产物加载无错；余为2部分text、26无可用load、1仅table-only、18缺包，逐项具名原因含旧current-source producer记录。44trusted0verified/41最终目标，80policy更新及最终回滚detach0；1115984PG事务失败0/解析错0/pg_amcheck0、8000键字节连接0错。79步syscall0.064501–14.338387ms/中位0.195825，2624client/transition行保留，非孤立内核暂停/因果收益。重编修复的zap_other_threads窗27实发1、release_task与lock_task_sighand窗36实发2，应用正常但无逐入口执行witness。388原文件239.558MB/收据资源、全部窗口/失败/分布及两reader旧表在update-stream-20261124/continuous-20261128；31→32仅修正table-only失败误并入text完整率，六数定义不变，无guest重跑。两个请求流均完成，论文/冻结镜像/设置未动。
USECASE11-28 RQ2具名修复：2354仍为2/12有文本、0/12全产出文本（2317为11/12、4/12）；聚焦2410/2411 92全加载、41文本/6操作表实发及应用完整性通过。闭合08/09/10重发射2458完成98/98/100入口/生产失败0；2400于03:10:40完成12条；range2452完成0/六TU各35 lowered根，buffer2456完成0/14TU含两失败提供者；余静态名2460完成0/四TU各114根；三个真实刷新报告dry0，七版所有改变Source持有者重组成2472运行，无新完整流。增量Source持有者重发射单测2459通过。流排序改读79条保留时间，避免kernel部分克隆上游对象下载。case2匿名mmap2443完整五对WITHDRAW，中位+32.878661572s/ratio1.174666882，十臂完整性0/五候选trusted发布恢复1/1，超时控制32/候选47，全部p99/host已留；旧冷读2397不重跑。新堆增长brk补丁/宏生成真实__x64_sys_brk，producer2463及脚本dry0，2464十臂全尝试后INCOMPLETE：九完整臂/四完整对，控制03仅BIOS前缀缺最终数据；五候选trusted发布恢复1/1，无五对中位数/KEEP，未重跑；2466未启动后主机读取保留缺失，普通2465完成：原版verified/候选-13R6ptr_or_null，site2失败189待定，旁报非门槛；无较大收益结论，暂停从同一画像继续投填充策略。raw不删，闭合IR gzip2461完成0，9114逻辑文件2.205GB→1.158GB，raw字节保留；镜像/内核/设置/论文未改。 03:58存储任务：2479闭合阶段/旧归档gzip完成0，28252文件6.065GB→3.142GB，raw原尺寸清单保留，完成时可用33111691264B≈30.84GiB；16–18仍活跃未压。2477映射/打开文件跳过及mtime恢复测试通过；2480实际无变化重放复用14的107入口/无新旧尝试归档，仅10578结果字节。下一完整流须等2472返回后补压剩余阶段。
