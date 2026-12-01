# Current implementation work

The [generated function table](function-status.md) owns receipt-backed results.
This file records current assignments and next work.
The [design index](design/README.md), [formal design](../formal/design.md)
and [CONTRIBUTING.md](../CONTRIBUTING.md) retain their authority.

Earlier assignments and outcomes are retained in implementation history and the owning experiment reports.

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

Current owners and tasks: the Code ownership table below and docs/maintainer-todo.md. The workstream table before 2026-11-14 (IMAGE/RUNG2, LINK, LIVE, VERIFIER, MEASURE, REPRO, TEST) and the case-study workstream assignments the 2026-11-14 21:05 section replaced are in archive/history/2026-11-15-implementation-superseded.md.

## Remaining mechanism backlog

These are remaining mechanism or model obligations. Additional verification checks follow the standalone integration boundary in [CONTRIBUTING.md](../CONTRIBUTING.md).

| Items | Unclosed work; not a claim that a second job is running |
|---|---|
| C5 | Native symbol/export/binding classes identified in current compiler and image outputs |
| L5 | General owner discovery, pointer indirections, live population/lifetime admission and complete type intake; [takeover report](../experiments/v-linking/lnk-takeover/analysis.md) |
| L9 | Mutable holders, preinitialized deferred inheritance and complete graph reclamation; [mapping limits](../experiments/v-linking/l9/mapping/analysis.md) |
| Standalone verifier contracts | Additional argument, provider, field and context checks remain outside the production pipeline under [verifier/](../verifier/README.md), following the maintainer's current instruction. |
| F8 | Formal context/source-effect obligations and correspondence to the standalone verifier; integration follows the current maintainer instruction. |

Use the [README build/test path](../README.md#build-and-test) and
[function-check documentation](testing.md#function-checks). A focused control,
a successful process launch or a saved receipt cannot replace the complete
current-cohort result.

## Code ownership (2026-11-14)

2026-11-22 current will assignment: VERIFY is the one continuing workstream for
standalone composition and load/unload obligation reporting under `verifier/`.
KOPS is stopped; USECASE on phobos-vt runs the real packages and measurements.
The [manual interface and handoff](../verifier/tools/componentizer/effects/loader.md)
does not change the image pipeline or the formal design.

The maintainer, 2026-11-14 (through the kprog maintainer, for all research projects): "明确记录, 以后建议每个 workstream 负责一部分代码. 所有 research 都生效". Each workstream owns one part of the code, so its work rarely touches another workstream's part and the workstreams do not wait for each other. A change in another workstream's part goes to that workstream as an exact patch or sentence in its handoff-note.md, or is agreed in the Workspace's coordination.md first. Two workstreams that keep changing the same part are merged into one.

| Workstream | Workspace | Owns |
|---|---|---|
| VERIFIED | will (verify) | the verifier in kernel/kernel/bpf (all but the KOperation parts) and verifier budgets; verification and census tools in tools/aot (verifier_diagnostics, the verify-only census and subset targets); experiments/verifier/ |
| KOPS | will (verify) | the KOperation semantics and descriptors in the kernel; tools/aot/native_sequence.py and the native-sequence lowering; runtime/tests/fixtures/inlineasm*; experiments/verifier/*/kops/ |
| CORE | phobos-vt (configurations) | the build pipeline and its locks (experiments/edit-loop/, tools/aot/tree.mk, tools/aot/build.py, link.py, export.py, place_sections.py); tools/jobs and tools/kvm_guest; the live transaction and composition runtime; experiments/usecases/component-composition/; experiments/correctness/ |
| PERF | phobos-vt (configurations) | the compiler and code generation (tools/componentizer, the LLVM BPF backend patches) and the x86 JIT (kernel/arch/x86/net); performance measurements |
| CONFIGS | phobos-vt (configurations) | configs/ and the per-configuration build fixes; the measurement command and experiments/measure/ (runs.csv and per-definition tables of every configuration). The measurement's own steps are the command's: the live transaction is `tools.eval live`, and the rung build and live window are `tools.aot.tree` steps behind tree.mk's `rung-build` and `live-in-window` targets |
| USECASE | phobos-vt (configurations) | experiments/usecases/uc1-specialized/ and the specialization tooling it uses |
| Maintainer | both | docs/design.md, docs/design/, formal/design.md, docs/user-instruction.md, docs/implementation.md, docs/paper/ |

## Case studies the maintainer approved come first (2026-11-14 21:05 UTC, supersedes the 18:40 assignment)

maintainer decision / "不要随便改". The report is back at version 2 (five case studies); version 3 and its two added case studies (ext4 per mount, live driver upgrade) are withdrawn, and nothing in the case-study list changes without the maintainer's word. Approved by the maintainer's own words, in this order:
- Real-time and general-purpose processes on one machine ("这个我很喜欢!! 记住"): PERF, starting with a feasibility measurement of a real control loop under real load (the 11:58 audit's facts on the preemption model hold and are reported to the maintainer).
- An agent changing its own kernel ("允许 agent 进程自己安全的修改自己的内核代码", "这个本来就是我说的"): CORE, after the per-object publication mechanism.
- Large applications switched mid-run per file, request or process ("大型应用也跑一下, nginx redis 数据库, 要安排进去 ... 比如说跑一半的时候换啥, 按照文件/请求/进程等等"), with use case 1 ("对每个 request / 每个文件和进程的组合定义特定的内核 function, 性能改进"): USECASE, with CORE's per-object publication mechanism (approved 18:40, needed for per-file and per-request switching).
The other case studies of version 2 wait for the maintainer's word.
USECASE11-28 RQ2连续流完成：上游2317/2320/2326完整0，单boot14×30s/12不同记录(14候选，18–20一版本)，11/12至少一text入口、4/12全部已产出text入口实发，非完整patch率；19trusted0verified/4最终目标，回滚detach0，200179PG事务失败0/8000键字节连接0错。修复流2324/trial1795892528945381511及2325/2332/2333完整0：79commit103函数、81窗口/405应用行，34/79至少一text实发、32/79全部已产出text实发、31/79全产物加载无错；余为2部分text、26无可用load、1仅table-only、18缺包，逐项具名原因含旧current-source producer记录。44trusted0verified/41最终目标，80policy更新及最终回滚detach0；1115984PG事务失败0/解析错0/pg_amcheck0、8000键字节连接0错。79步syscall0.064501–14.338387ms/中位0.195825，2624client/transition行保留，非孤立内核暂停/因果收益。重编修复的zap_other_threads窗27实发1、release_task与lock_task_sighand窗36实发2，应用正常但无逐入口执行witness。388原文件239.558MB/收据资源、全部窗口/失败/分布及两reader旧表在update-stream-20261124/continuous-20261128；31→32仅修正table-only失败误并入text完整率，六数定义不变，无guest重跑。两个请求流均完成，论文/冻结镜像/设置未动。
USECASE11-28 RQ2具名修复：2317为11/12有文本、4/12全产出文本；旧失败保留。2506完整guest预加载OOM、0策略切换/INCOMPLETE；共享BTF/对象路径修复中。2518 stage12单模块主机完成0/103入口/零生产失败；2537复用stage14的62对象链接成功/107入口/压缩对象4647527B，无Source或镜像重编，本次成功尝试及包26104751B<2GB。2536等现有frame/类型/导入控制通过。2539及2542只降低五版本各一个缺失Source提供者，未重做原97函数，无C前端；四版本任务规划785046656B。2541只重组stage13两组件、复用91入口，后因旧.o已压为.o.gz在准备阶段失败；公共读取/单层运行包及未绑定输出恢复已修复，2543控制/2544仅两模块14入口绑定恢复已提交，尚无新guest或实时应用比例/窗口/暂停结果。当前可用26770288640B；原始数据和coordinator压缩原大小清单保留，后续不重生成整阶段、单任务规划<2GB。剩余14/16/17/18调用组件修复及最终流尚待完成。case2较大收益未达成；79真实fix流2324完成不重放。镜像/内核/设置/论文未改，上游kernel对象不读。

- DEFECT / item 12 / 2026-11-29: EXISTING_SET_RECORDED; pairs 103; verdict groups recorded; pair 60 outside hunk; pair 101 both 61@848 inside hunk; older logs 26 CLOSED_UNAVAILABLE (raw path absent); final observed pre-fix hunk matches 1; open correspondences 55 with named causes; raw-log restore dependency CLOSED. [Record](../experiments/usecases/uc2-agent-self-change/defect-pairs-20261128/analysis.md). 2660 rc0: copy_process old/new rejected/-13, PC25, old line2010, hunk match0; raw_verdicts85/103, verdict-open18, confirmed-hunk1, nonmatch31, correspondence-open36.; 2674/2675/2676=0, DF097 local callbacks, old/new load_infrastructure/-2 con_mutex; Native data con_mutex/mbox_cons absent; raw_verdicts85/103.; 2683/2684=0, subprogram correspondences +5, hunk_match1/nonmatch36/location_open31.; 2687/2688=0, raw_verdict_pairs85/load_complete_pairs83, incomplete_pairs20; pair64/94 Native providers absent.; 2693/2695/2696=0, program_refusals7, instruction_location_open24, hunk_match1, complete83/103.；2026-11-29 第 97 对存储加载缺口关闭：2746 三项测试通过，2747 组件生产通过，2749 两侧 REJECTED/-13；旧版指令 55 对应 include/linux/list.h:191，FILE_UNCHANGED。2750 汇总完整加载 84/103、加载缺口 19、原始双侧代码 86；确认改动命中 1、不命中 37、指令位置未定 24、程序级拒绝 7；未解决并集 43。记录 source-native-storage-evidence-20261129。；13 对双侧配置/声明上下文记录于 frozen-component-context-20261129.csv，配置未改动，未重放。

DEFECT: `BLOCKED_FROZEN_INPUTS`; `LOAD_COMPLETE=85/103`, `LOAD_OPEN=18` (`CONFIG_CONTEXT=13`, `NATIVE_PROVIDER=2`, `VERIFIER_STATE_OOM=3`), `CORRESPONDENCE_OPEN=2`, `HUNK_MATCH_CONFIRMED=1`, `FINAL_TOTAL_UNAVAILABLE`, `QUEUED_JOB=0`. [Record](../experiments/usecases/uc2-agent-self-change/defect-pairs-20261128/analysis.md).
USECASE 2026-11-29 11:32：公开Source存储链接缺陷已修复2e7b575e6f；旧链接器2634复现失败，增量构建2635/安装2639均0。现有控制2636因夹具缺BTF指令位置在加载前失败，修复后2637真实Native KVM两对象BPF test_run均0，验证两种链接顺序、跨TU共享写读及同名局部存储独立。实际stage14两trace提供者2638组合0，tracepoint/key保留原名、可变初始化及version-storage；__SCT__可变调用及Native更新语义仍未修复，不称完整patch/应用成功。2631仍在原六late包预加载，未进入窗口/无应用结论；完成后独立提交reader，即使KVM失败也收证据。无流重放/镜像或论文改动。
USECASE 2026-11-29 11:43：现有producer2640将stage14两个trace提供者编成单组件0；实际KVM2641外0但组件1/收据−2，libbpf在提交程序前缺__SCT__tp_func_ext4_fc_lock_updates BTF，两program ID0/无发布。公开存储修复不等于可变调用闭合。具名收据遗漏修复30803fbad1仅冷加载时保留原libbpf末warning，原输出/错误/tier/发布不变；2642 live+嵌入export构建0、2645已有控制1/1.34s、2646相同ELF实KVM仍组件−2但两load_rejection均保留具体符号、2647安装0。worker2644缺输出目录assert134/外1留证，补数据目录后2648既有fixture0。2631六late步骤均已部分入口选中，七次transition已留；最终应用/回滚/导出尚未完成，不报完整patch或应用成功。无全流重放/镜像、内核、参数或论文改动。
USECASE 2026-11-29 11:56：2631/2649/2652原8窗完整：六late版本均有text入口在线选择，仅stage12全产出text；其余五版各缺ext4_fc_commit/SCT，非完整patch率。32群逐步gap分布及40应用窗行已留，PG总802577日志/worker0/check0，8000键与连接/客户端0错，rollback/detach0。整体仍失败：控制器完整最终JSON后SIGSEGV139，无串口内核故障头，原因未定；不混成应用/全流成功。收据遗漏修复30803fbad1及实KVM2646通过具名诊断；2651 BTF生命周期和2654六空版本策略/退出两对照0，未复现。2655/trial1795953340822380998已提交同六包无应用/无计时窗口/faulthandler退出隔离，23GiB可用，Native2GiB4CPU/8GiB AS，无组件或镜像编译。Source可变绑定仍open；原12版本/79fix流未重放，论文/冻结设置未变。
USECASE 2026-11-29 12:24：2655同六late包无应用/零计时窗口退出隔离完成0，实际launch/controller0、stderr空、rollback/detach0；stage12产出text52/52，其余51/52、53/54、54/55、58/59、58/59及五个SCT缺根保持。加上2651 BTF和2654空策略均未复现2631退出139，不称修复/全patch或原应用运行通过。原始输出/收据/逐步失败及transition已留controller-exit-isolation.json；继续Source可变调用绑定，原应用失败保持，无cohort重跑/镜像编译/冻结项或论文改动。
USECASE 2026-11-29 12:33：2631退出139的三项无应用隔离2651/2654/2655均未复现；现有stream控制器启用标准faulthandler，提交3bc043095d/c0fd70a780已推。原六包/连续应用/30秒窗口的唯一具名应用上下文诊断2657/trial1795955381738392070已实际启动，队列选中USECASE/kvm/8GiB参考及AS上限，启动前26GiB可用，精确dry0及请求已留。未重放原12版本/79fix流，不作收益或139修复结论；五SCT缺根及原应用失败保留，镜像/内核/设置/论文未动。下一步实际控制器退出与回溯、PG/连接完整性及raw，再修真实原因。
USECASE 2026-11-29 13:28：2657具名应用上下文退出诊断及reader2661均完整0：launch/controller/PGworker/check0、八窗/40应用行，rollback/detach0；faulthandler未触发，串口无故障头，未复现2631退出139，不称定位或修复。六late版本均有text在线选择，仅stage12全产出text；其余五SCT缺根保持。逐步syscall及32群gap分布/所有失败/原始归档已留cumulative-late-exit-diagnostic-report，PG总604612含预加载/解析错0、8000键/客户端/HTTP连接0错。原2631失败保留，不重跑同组；继续Source可变调用绑定，未改论文/设置/冻结镜像。
USECASE 2026-11-29 14:03：Source初值实际缺陷修复：2665真实Native KVM test_run0/探针3（数据与函数指针初值均错）；共享冷加载Source初始化及私有函数section+offset修复后2677同探针0/launch0。2679增加数组元素指针，非零symbol offset+addend亦initializer/test/probe/launch0。2678四工具build0、2680安装0、2681既有export worker0；原失败/原始数据/ELF重定位与收据均留source-initializer-diagnostic.json。方法路径无新增初始化/lookup/check，临时BPF初始化为trusted，不当verifier证明；五版SCT绑定仍未修复/无完整patch声明，原139保持，未重跑应用、改镜像/内核/参数/论文。
USECASE 2026-11-29 14:21：既有NativeSequence单程序可变直接调用KVM2686完成0：trusted加载/Source初始化/test_run/探针/launch0，八参数普通目标454/1463，三次直接调用随Native更新为454→1463→454，真实目标切换及恢复生效；2685适配工具增量build0，两job内核CC/LD/AR0。原始数据/ELF段/选中请求与收据留source-static-call-diagnostic.json及统一analysis/CSV。仅证明已执行单程序primitive，跨program共享key、Source地址重定位与真实SCT流接入仍未完成；五版缺根及原2631退出139保持，无应用重跑/镜像或论文改动。
USECASE 2026-11-29 14:40：共享Source key冷链接实KVM2689/trial1795962971364797170完成0：分配程序单key、两个独立consumer加载/Source初始化/主与peer test_run及探针/launch均0，普通目标454/1463、两程序直接调用均454→1463→454；八个Native未定义引用绑定同一非零地址，原key定义仅一份。原始linked ELF/输出/请求收据留source-shared-static-call-diagnostic.json及统一analysis/CSV。owner显式bpffs保留至guest关闭，未当自动寿命/回收证明；普通PROG_ARRAY末user引用会清空，故不能仅凭bind_map保留owner。共享API尚未接入生产加载器/真实SCT lowerer，五版缺根保持，无应用重跑/冻结项或论文改动。
USECASE 2026-11-29 14:49：2691新Source map→Native key指针初值控制真实KVM完成0：基址及+8两个R_BPF_64_ABS64 addend在主/peer程序均匹配真实地址，旧Source函数指针初值与两组454→1463→454亦通过；分配/加载/初始化/test/probe/launch均0、内核故障头0。Source普通ELF符号与NativeSequence符号共用冷地址绑定，初值器保留SHN_ABS addend，无方法路径lookup/check。2692四共享工具构建0，旧export_object unused警告保留，内核CC/LD/AR0；统一证据/收据/原始linked ELF与CSV已留。owner仍显式pin至guest关闭，生产加载器/真实SCT生成及完整寿命未接入，五版缺根未宣称修复；无应用重跑或冻结项/论文修改。
USECASE 2026-11-29 15:17：10778006b9新增现有BPF producer的Source native storage生成：按既有version.storage所有权及Native asm引用保留共享分配/aggregate字节/指针初值，生成原NativeSequence冷程序和元数据，不复制Native导入。2697编译器/适配器构建0；2699真实Native KVM自动C定义→两个共享Native全局/40B数据，普通及Native初值/主peer tests/probes/launch均0，9/13及self+8正确、主写42 peer可见、两组直接调用454→1463→454。Static-call字段初值经Native原update同步实际调用点，非仅写key.func。2700四共享工具构建0，内核CC/LD/AR0；完整raw/元数据/请求收据在source-native-emitter-diagnostic.json及统一analysis/CSV。owner仍显式pin，真实SCT声明绑定与生产加载器/完整寿命未接入，五版缺根保持；未重跑应用流或改冻结项/论文。
