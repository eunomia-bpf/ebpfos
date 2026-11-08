# VTOOLS 版本表与执行计划 — 2026-11-05

观察窗口：2026-11-06 00:42–00:57 UTC（操作员当地 11-05）。没有改动远端仓库、编译器、输入、规则、任务或队列；没有构建、提交、推送或删除。这是清理前的观察记录；下方执行计划已由操作员本轮直接授权。

唯一建议：保留 rung6 Native50/AOT51 的数据与行为作为回归基准，在现有 main 上前向收敛其编译器机制。rung6 B 的已提交主机代码为 29818ac126；不是一套可以直接标记为该提交的完整 Source/compiler/kernel bundle。禁止把证据发布提交冒充实际构建提交。

## 已接受 A/B 与实际版本

| cohort | 实际主机仓库提交 | 编译器/内核身份 | 收据与相对 main 的差别 |
|---|---|---|---|
| rung1 Native49/AOT51 | 未捕获；6e75701de2 仅发布证据，fe796f3dd5 为 TEST 采纳 | /workspaces/VERIFIER-inputs/rung1-current/compiler；最终 v6 backend。内核基底 2145f9d7f175，含共享工作树改动，非完整不可变版本 | results/rung1-minimal.tar.gz::rung1-minimal/native49-frame-memory/{function-check.json,aot-status.json}，rc0，181.223959s。最小配置，旧混合 profile |
| rung2 Native42/AOT45 | 未捕获；8124df8b52 仅发布证据 | global-types profile；callback-repaired census packager。内核基底 34d129c5dd1d，含共享工作树改动 | results/rung2-network.tar.gz::rung2-network/current-v6/function-check-function-address/{A-status.json,B-status.json}，A0/B0，5.933695s/220.019208s。网络 cohort |
| rung3 Native36/AOT50 | 未捕获；3923879950/e3ec637463 仅 A/B 证据发布 | 同 global-types profile、rung2 census；匹配 export engine49；完整内核提交未知 | results/rung3-filesystems/full-source/rung3-acceptance.json；2026-11-03T22:39:16Z，A0/B0。文件系统 cohort |
| rung4 Native37/AOT46 | 未捕获；8a0ed85d41 仅发布证据 | 同 global-types profile、global-VAR BTF；匹配 engine44；完整内核提交未知 | results/rung4-isolation/full-source/rung4-acceptance.json；2026-11-04T18:40:13Z，A0/B0。boot-04-isolation/00-{native,aot}/version.gz 确认 37/46 |
| rung5 Native37/AOT46 | No separately captured host commit or A5 build | Adopts rung4 identical configuration and actual A4; same Native37/AOT46 manifest | results/rung5-bpf/full-source/rung5-acceptance.json, 2026-11-04T19:38:03Z; separate canonical B pass 24.041252s. This is shared-A adoption, not a separately executed A5 |
| rung6 Native50/AOT51 | A c0109d06753f86ee5e4383e03739b95f6b01cdf9；B 29818ac126df274682ddb9597924a7df2efb80fa；两份 snapshot drafts 均空 | Source global-types；独立 rung2 census；canonical pahole-global-vars。Native50 在 /workspaces/rung1-inputs/06-full/native-symbols。冻结内核 /workspaces/aotinit-inputs/source 无 Git 元数据，完整提交未知 | results/rung6-full/full-source/{native50-resume,native50-boot-complete}/source-state.json；A-native50-resumed-junit.xml、B-native50-complete-junit.xml。最完整的已通过保存配置；不是当前 main 的新 Source 重建 |
| 当前仓库/构建输出 | 2026-11-06T00:54:46Z main d94f1ad9cb44807ec4b0a10c674bcc647311c0fc；kernel 81cbe1a0f17b0f99d658a25dc9a7abd9e1d3f38b | main 对应 CMake 构建位置 /workspaces/.agent-state/toolchain/01b19c42b89e91ad；位置 key 不是提交或整套二进制身份 | rung6 历史 pass 不资格化此 main/kernel。B snapshot 对比 llvm_bpf 目录 13 个文件字节相同，CMakeLists.txt 不同；目录外的 Source/packager/编排也已修改 |

Rung6 的 Source 编译器实为组合 profile：/workspaces/asm-inputs/build/rung2-compiler-global-types；独立 census 为 /workspaces/rung2-inputs/build/census-unit。原 asm/VERIFIER/rung2 生产者目录现已不存在。不能虚构一个“rung6 store key”。

共同 backend v6 身份：14cafa4f78b1f0696804665d8b840bedc70b4d77b29780714bb42137d3b12c39，提交 5adb71385c。rung2/3/4/6 的 global-type extractor 身份：fdf35a579ffd71244a4d3b3be706e0c8bf1d1013f4c23bce120f638263f5e94f，提交 7fea46a53d。来源：experiments/p-compiler/{native-line-info,global-type-sharing}/config.json，experiments/aot/a3d/{rung1/compiler-snapshot,rung2}/config.json。身份仅作来源证据，不增加校验 gate。

Rung6 全保存配置的 workload 是 BusyBox、virtio console/block、共享 BPF control；没有请求网络、ext4/overlay、namespaces。保留 rung2/3/4 的独立功能证据；rung6 不是这些功能的并集。

## Store 与当前构建身份

402 行逐 key 清单：VTOOLS-store-toolchain-20261105.tsv，观察 2026-11-06T00:54:19Z。协调者先前 397，本次初读 398，末次 402，盘点期间其他 lane 持续产出。

- 279 个纯 test 目录，3 个 test/units 混合目录，120 个工具/插件目录。
- tools/toolchain/__init__.py::path() 按单个二进制内容生成 /store/toolchain/<key>/<name>，不是按完整 compiler suite 分配一个 key。因此 402 个目录不等于 402 套编译器；只保留一个这种 key 会删掉不同功能的工具。
- 30 个 CMake 构建位置的全部 key、源路径、kernel 路径、bin 数：VTOOLS-build-roots-20261105.tsv。
- 01b19c42b89e91ad 是当前 checkout 的配置构建位置；ef238371d50fb810 是 rung6 B complete decoder build；1787e307cbcca267 是早先失败的 rung6 B capture。构建位置本身不能证明所有 bin 都由当前 main 构建。
- 不执行构建的逐字节比较显示当前 01b build 的 bpf-codegen 对应 store 8e8290ee1c52120e928a55c7e770c231c57e9a9bd4f1981bb1e0dbe3492044e7；memory.so 对应 fbdff93a80a89f1693ba1ce84f6b14554a060848f56fe58509c56fc5e76e1de9；loader 对应 ea13709acc91451a1a6f582cad457bf933d93cc870677e886eb84ad1fe5c6b88；native-functions 对应 92d627fd2ecbd573216dd4b4775c08a1fa8a3deac757701ce072a2f53fc56421；pahole 对应 3251545a824be3d57556911d62d625af80328f6cc7c3ada02f3d30532c7ac330。当前 units(2114936 bytes)/census-unit(1262168 bytes) 未与现有同名 store 文件匹配。
- 所以“当前整套唯一工具链已固定且通过”尚无证据；应以一套源/profile 收敛，继续使用现有多目标产物存储，不引入新的 suite verifier、gate 或 provenance manifest。

## 18 个私有 compiler profile

以下 rung1 简称均位于 /workspaces/rung1-inputs/；省略号展开为 compiler-20261031。它们的完整路径连同其他副本及 scratch 在 VTOOLS-private-and-scratch-20261105.tsv。

| 目录 | 组件来源/与前一版差别 | 保留引用；通过范围 |
|---|---|---|
| compiler | 原始混合编译器；units.next 与多个 codegen 变体 | rung1/self-reference/current-rung.json 的 koperation-ids |
| compiler-matched | 旧 matched 工具 | experiments/measure/ladder/config.json |
| compiler-dynamic-matched | matched 硬链接组，换 native-asm backend | rung1/dynamic-callees/analysis.md |
| compiler-20261031 | frontend/helpers 75a1683bcb4655f59545630919b5336064022bdb，LLVM18.1.3 | compiler-snapshot/config.json；source-snapshot-focused-kvm |
| …-koperations | backend 71a2b57d61e3277ec075f3725ddf8c68047359c1 | binding_refresh；koperation-producer-compatible-kvm |
| …-pools | backend/packager c3866fa6f078d3d03b67b5f604171c5ede4e029e | pool_refresh；pool-producer-kvm |
| …-physical-btf | packager f2841798fc9127a3ce335f4bfbd018916793d1de | physical_btf_refresh；physical-btf-entry-kvm |
| …-volatile | memory 359006ef581c7b3e5d0928d85000e9d1e5d6a12e | volatile_memory_refresh；volatile-producer-kvm |
| …-derived | packager 7dd6d9f2445f20509f6205971a9b2fe98d8898ba | derived_helper_refresh；derived-helper-producer-kvm |
| …-lazy | extractor b0eea25978ba1b88f7706674e6c8fbdcebb12757 | lazy_extractor_refresh；lazy-extractor-producer-sdk-kvm；UC2 real-bugs 仍使用 |
| compiler-final | units→compiler/units.next；codegen→compiler/bpf-codegen.committed | storage-symbols/config.json 的历史 selection_command |
| compiler-next | 同 units；codegen→compiler/bpf-codegen.named | rung1/config.json；startup-source/config.json |
| /workspaces/UNITS-inputs/compiler | 独立 units，部分 helper 与75a硬链接 | archive/experiments/units/analysis.md；rung1/self-reference/config.json |
| /workspaces/repro-inputs/compiler | 后期完整工具副本 | repro/compiler-source-alias/analysis.md |
| /workspaces/repro-inputs/queued-input-retention/compiler | 44项；未找到完整路径直接 tracked 引用 | 父级 queued-input-retention 实验保留 |
| /workspaces/LIVEAOT-inputs/coherent-abi/native/compiler | 47项 | 父级 coherent-abi 被 LIVE 分析引用 |
| /workspaces/LIVEAOT-inputs/coherent-abi/native/compiler-current | 47项 | 同上 |
| /workspaces/LIVEAOT-inputs/coherent-abi/request-native/compiler-current | 44项 | 同上 |

旧组件的 focused KVM pass 不是整轮 A/B。没有证据把其中任何一目录直接认定为 rung6 完整编译器。12 个 rung1 profile 的主要工具 inode 没有与 store 根层工具匹配，内部存在硬链接；目录不是独立源版本计数。

.agent-state 的另五个历史 source/test 树：toolchain-archive.fx7Ijf、toolchain-clean.IoIJTS、toolchain-cli.5vr7ws、toolchain-comparison.HxF4ay、toolchain-comparison.run.bMgbiw。当前30个构建 key 中多项仍引用它们；不能先删源再保留一个坏构建根。

/var/tmp 全深度命名工具扫描：100 个顶层 compiler-source-* 是提取 IR scratch；14 个 bpf-codegen 全为测试 symlink，均解析至 /usr/lib/llvm-18/bin/llc；79 个 units 全是测试 fixture 脚本；仅 /var/tmp/cmake-probe/CMakeCache.txt。没有找到名为 census-unit 的文件；未出现不可读目录。这不是对任意命名未知可执行文件的 ELF 全盘普查。完整命中路径均在 private-and-scratch TSV。

## 所有 *-inputs 与 retained cohort

| /workspaces/<name>-inputs | 内容 | 保留引用；取代情况 |
|---|---|---|
| AOTDEMO | native/startup/component-AOT 图像、Source/准备/导出 | aot/aotdemo、UC1、UC2；旧配置，有引用 |
| AUDIT | review fixture/build/patch | audit/2026-10-31、review-*；历史诊断归档候选 |
| IMAGE | symlink→rung1-inputs | 别名，不是另一份 |
| LIVEAOT | native2-live、single-entry-table、coherent-abi、scoped-rung1 | liveaot/current-rungs、docs/testing.md；有引用 |
| TEST | rung失败输入、A/B、guest配置/状态 | testclean/analysis.md；不能整根删除 |
| UNITS | compiler/build/exporter、continuation | units分析；旧完整 Source 生产者 |
| autobind | symlink→link-inputs | 已退役别名 |
| inlineasm | transport、codegen-KVM、旧backend | startup-source、refusals分析；旧机制证据 |
| link | 仅 RETIRED.md | 已指向 nums/build/retired-link-inputs-20261104.tar.gz |
| measure | 多代 rungs、staged/live/supplied-rungs、exports/build | measure/ladder、早期 rung6 分析；旧 cohort 有引用 |
| nums | runtime Native1/2、组件/测量/恢复输入 | runtime-rungs/retained-components、LIVE 分析 |
| perf | 2026-11-02-rung1、2026-11-03-rung2 | UC1 codegen 分析；历史对照 |
| ptview | image/BTF/module/controller/commit文本 | formal-f7/f8、tree-triage |
| ptview-pcid | PCID image/module/controller | v-linking/l8-pcid/analysis.md |
| repro | native/image/object/IR/compiler/cache/故障输入 | a3d/repro 与各子分析 |
| rung1 | 旧Native32、rung2/3/4/6捕获、12 compiler profile、build/export | 主梯度分析与收据；含当前保留 rung6 数据 |
| uc1 | stock/实验源、图像、编译与配对资料 | usecases/uc1-specialized |
| uc2 | real-fixes源对、消融、SDK、validator | usecases/uc2-agent-self-change、real-bugs |

rung1-inputs 的11个编号 cohort：

| 目录 | 保存内容 | 状态/引用 |
|---|---|---|
| 01-minimal | config/tiers/link/counts、native-export/prepared | 旧基线；rung1 分析 |
| 01-minimal-matched | startup-export/full-bindings | 被 dynamic/current 接替，保留历史引用 |
| 01-minimal-dynamic-matched | full-export/retained-compiled-inputs | 旧动态 cohort；rung1 动态分析 |
| 01-minimal-dynamic-control | startup/dispatcher/early-PIC/pool图像 | compiler-snapshot 分析；控制组 |
| 01-minimal-empty-control | empty/incomplete-source独立图像 | empty-inputs 分析；控制组 |
| 02-network | 旧native/object/IR/module | 被 current-v6 接替，保留历史 |
| 02-network-dynamic-matched | 旧network捕获 | 同上 |
| 02-network-current-v6 | 更新native、Source、完整aot-inputs | rung2 接受资料；保留 |
| 03-filesystems-dynamic-matched | 旧filesystem捕获 | rung3 分析；保留 |
| 04-isolation-dynamic-matched | 两版export-kernel/image、completed-source-ir归档 | rung4 结果；保留 |
| 06-full | native-symbols/native-subsystems/current/image/export-kernel-native-entry、source-ir-native48.tar.xz | rung6 最终接受数据；唯一主回归基准，保留 |

## 收敛时保留的组件与提交

这些组件已在 main 的历史中；无需重复 cherry-pick，更不能用旧 profile 覆盖 main。

| 必要组件 | 提交 |
|---|---|
| KOperation 绑定、constant-pool BTF | 71a2b57d61、c3866fa6f0 |
| 无 source-debug 的 physical BTF、derived-helper sections | f2841798fc、7dd6d9f244 |
| volatile memory lowering、lazy aliases | 359006ef58、b0eea25978 |
| original entry 地址、native-import 常量重构 | 43df0040b1、1f475108cf |
| native transfer/frame 地址、BTF零字节行处理 | ea9c570143、5adb71385c |
| immutable global-type extraction/profile adoption | 7fea46a53d、36c9644b32 |
| private-convention provider closure、native/replacement pool relocation | b080b29af7、698f925af7 |
| native-entry/global-VAR BTF、device-table symbol retention | kernel 953da4cd2008、f71bc1cf9d53、d8428df7919f |
| 新main的 Source alignment、runtime-patch extraction、protected CALL extraction | 09dc7beab0、df0bf1db1d、af979c7ee0 |
| 新main的 native extern sections/reachable helpers/missing-debug prototype | 25df66ebb1、30ba12e952、fe39dad8e9 |
| 共享 CMake/Ninja migration、libbpf flags | 13be06041c、8642968589、21818bd2e4、3acd0fd261 |
| 已删除的 admission/Source-control checks 保持删除 | 6687b70b96、c18eba53b7；复制旧 compiler 可能把它们带回来 |

## 可移除项与保护边界

1. 当前可无条件删除的整根 *-inputs：零。402 个 store key 也未获得逐项“无人引用”的完整证明，不能全部视为废弃版本。
2. 批准后的精确退役候选是 private-and-scratch TSV 列出的18个私有 compiler profile、五个历史 toolchain source/test 树、100个 extraction scratch、79个fixture脚本、14个fixture别名以及已释放的旧CMake构建根。先迁移现存消费者到唯一源/profile，保留收据所需原始数据；再次核对运行与排队引用后，保存至 /workspaces/.agent-state/assistant/version-removed-20261105/ 再移除原路径。候选不是已经证明能立即删除的清单。
3. 402个store目录按不同 target/功能审查。过期同target产物可在结果不再依赖且已留存后退役；不同target的唯一产物不能按“多版本”删除。用现有 source-state、现有工具链路径收敛，不新增检查器、运行时检查或 compiler check。
4. 保留所有 accepted raw receipt、Native/AOT图像、Source恢复档案、native输入、final export manifest/JIT/pools/sidecars。Native48失败证据、Native49无BTF失败证据与Native50成功证据分别保留；失败产物不能重新标为成功基线。
5. 2026-11-06T00:50:57Z：Pueue31 running，33–36 stashed，均依赖 snapshot 752954ecf8a83234e6d032f9af152084efbbed39faecbfb2b7098b157e6dc6fc；repo c373280c039c2bc532a4c703af727dc9220b3b59，kernel81cbe1a0f17b。保护该snapshot、campaign数据和关联工具链。一次进程无引用观察不能替代队列/结果依赖检查。
6. AGENTS.md 已有 One version only（操作员2026-11-05）规则，无需叠加另一条规则。现实现中的toolchain key是单产物key，协调者应在现有规则中明确唯一源/profile与多目标产物的关系，避免按一个产物key误删整套工具。

收敛后的新 main/kernel/compiler 组合需要其自己的真实回归收据；真实回归由 REPRO 使用本轮 version-ready.md 中的精确身份执行。保持历史前向，使用指定 commit_selected 路径并推送；不等待其他 lane、不重写/回滚已有提交。

## 本轮执行计划（已授权，2026-11-05）

操作员："不需要告诉我结论, 直接确保弄好"。本轮要求提交此表和计划并立即执行，落地后写 version-ready.md 的精确 commit、kernel pin、toolchain key 和必要参数。

1. 在现有 main 保留通过profile的设计机制及必要后续修复；不重复cherry-pick祖先、不复制历史混合compiler覆盖main、不重写或回滚历史。只有证明现有路径不能实现一致构建时才改现有模块。
2. 使用现有快照、工具链profile/key及CMake/Ninja路径，在现有队列构建所需工具。选定一个提交源状态；每target二进制key是缓存产物，不是独立可变compiler。无新check、suite verifier、manifest gate或独立构建实现。
3. 针对18个私有compiler、五个历史source/test树及30个CMake根，核对精确tracked/kept receipt引用和运行/排队消费者；保留有引用数据。确定无消费者的副本按原绝对路径结构保存到 /workspaces/.agent-state/assistant/version-removed-20261105/ 后移除原路径。100个提取scratch、fixture和旧store产物同理；不碰VKERNEL的kernel树。
4. 结果、镜像、Source恢复档案和manifest保留；代码留在已提交源中。不同target的唯一工具不按多版本误删。执行结果及精确归档/保护清单写回本文件。
5. VKERNEL负责kernel及parent pin，VTOOLS不提交其gitlink。ready只发布提交树内一致的main/kernel/compiler源；provisional31及030a+callx诊断引擎不作为接受基线。
6. 本轮提交和推送完成验证的源变更，使用指定commit_selected。REPRO从ready精确身份排队rung1 A/B及2–6；本lane引起的失败即时前向修复，不将构建或提交当作A/B通过。

状态：计划已记录，执行进行中，尚未发布ready或声称新A/B通过。工具链新增的现有key接口以实际提交内容为准，清理前表是00:42–00:57 UTC历史观察。

## Citation audit and executable retirement selection

The execution audit inspected 18,573 kept command/receipt/source-state/config/source JSON files and their specifically named JSON.gz variants, plus 116 toolchain/build-input/profile/compiler metadata files. It also inspected tracked references, queued requests, process cwd/exe/fd/maps and store symlink dependencies. No raw result was modified.

The exact 32 uncited inactive candidates are the CANDIDATES list in [retire_toolchains.py](https://github.com/eunomia-bpf/ebpfos/blob/0741f4abbe84d38cb2570c01bad87a942a48c7f5/archive/experiments/versions/retire_toolchains.py): one queued-input-retention compiler copy, four historical diagnostic source/test trees, and 27 obsolete CMake roots. The committed script rechecks live processes and nonterminal queue requests, preserves existing backups and records every rename under the operator's requested removal archive. It never falls back to copy/delete.

Seventeen compiler profiles remain protected by precise kept citations: all twelve rung1 profiles, UNITS/compiler, repro/compiler, and three coherent-ABI LIVE profiles. The latter are directly cited by source/roles commands, projected-formals commands and request-projected-formals commands, respectively; a parent-path inference was not used to protect them.

Protected configured roots are 01b19c42b89e91ad (kept frame-revisit command and current source), b2be13806b132125 (kept queue abi object request), and 85e241f49193491d (kept queue libbpf requests). Their dependent source trees remain: toolchain-comparison.run.bMgbiw, snapshot be6d0183 and results/test-functions-after-rung6-20261105T044657Z/committed-main. New roots created after the thirty-root inventory are not candidates.

Independent read-only review of the retirement script found no blocking data-loss or scope issue. Its live-use observation is instantaneous, so the citation/dependency audit remains necessary. No unit-test fixture or compiler/runtime/verifier check was added.

The current committed shared toolchain now has tools.toolchain.key and source-recipe per-target keys (d94f1ad9cb), superseding the implementation observation in the earlier table. VKERNEL published exact selection parent 627c951ba5f3e6159ef3bab6f787e7bd8eb69d10, kernel 8c4e45075c52f4533980ffc1257f278d74049dd6, logical toolchain 8f095c155286eaee1c805e769cd431a5a5b4ae4cc84851cea6461ebcee8ea650 with default flags. This lane's documentation and archival commits do not change that compiler source/profile. REPRO should keep one selected campaign rather than replay for documentation-only commits.


## Executed archival, 2026-11-06T01:07:54Z

The committed operation d0ccedb80276ff950eb21e524f90fe12879ce6ad archived all 32 selected directories. Every original path is absent and every backup directory is present. The exact source-to-backup mappings and timestamps are in /workspaces/.agent-state/assistant/version-removed-20261105/VTOOLS-retirement.jsonl. Restore is a same-volume rename from each recorded backup to its recorded source; original internal symlink strings are preserved for that restoration. No retained result or referenced profile was removed. The protected sources/builds and later-created roots remain in place.

The operation was independently reviewed, parsed before commit, committed and pushed before execution. Operational validation checks the actual directory locations, not a compiler/runtime/verifier gate. Additional same-target store cache retirement remains under citation audit; it does not change the selected compiler sources or require a second campaign.


## Additional cache/scratch retirement selection

The follow-up audit inspected 18,682 targeted kept metadata files, 80 compilation/manifest records, tracked and queue references, live uses and source symlinks. The four old stack-records.so keys added to retire_toolchains.py have no citations or live users; each directory holds only that artifact. The exact selected-profile descriptor is records/5f/5f33c2e68d5ba3d508a23481ba0087ebd811626d9c860359056558e0a329b844.zip. It identifies current stack-records.so key b04f04bc0cb314d83016e5b9e056dcc4a220f97966e4ffecc3221ba9d0901803 and only repository source tools/componentizer/idioms/stack_record_choices.cpp; that source and its recipes are unchanged by later SPEED work. The other duplicated targets lack an unambiguous selected-state cached descriptor and remain protected instead of guessed away. Distinct targets, mixed test/units directories and the cited libbpf/uapi roots remain.

The exact 100 compiler-source-* names are committed in SCRATCH_NAMES. They have no current tracked/kept-receipt/queue/compilation-manifest or live references. Their historical eight cited names are absent and not selected. Existing node scratch occupies about20MB, so this is a light data archival operation, not a build/job. Across the node/PVC filesystems, copytree(symlinks=True) must finish before removing the scratch source. Copy failure preserves the original. Workspace candidates continue using atomic same-volume rename. Source-to-backup mappings remain in the same retirement receipt; originals can be restored from the backup paths. No source compiler or native images are regenerated.


## Executed scratch and old-artifact archival

Commit19f52eb3cd019bdd67319182596f74b2fee10f87 completed the next104 items: four old stack-records artifacts and100 exact node scratch directories. Together with the initial32, all136 unique originals are absent and all136 backup directories exist. Scratch was copied completely across filesystems before deletion; restoration of scratch is by copy, while the36 PVC entries restore by rename. The receipt keeps every original-to-backup mapping and observed outcome. Cited producer inputs, profiles, current stack artifact, mixed store roots, kernel trees and new cache roots remain intact.

A read-only computation through the existing SourceKeys API produced97 target descriptors for the01b default/no-supplied-library graph. All503 tracked dependency paths match selected627c/kernel8c4e byte-for-byte after resolving one committed source alias; generated bpf_helper_defs.h is recorded as generated. No target depends on the later image_export.c changes. This map does not exhaust supplied-library variants and is not used as permission to erase them. Two old bins have no current recipe: source-control.so and test-whole_kernel-source_control-plugin. Nothing was compiled or measured by this metadata inspection.

The selected-source handoff remains627c/key8f095 as the ready record explicitly states. Later SPEED concurrency changes are outside that fixed selection. No new VTOOLS compiler implementation or compiler/verifier/runtime check was introduced.


## Final baseline-cache selection

The selected627c toolchain resolves per-target source-descriptor keys. The old byte-addressed cache namespace is not selected by that implementation. The final audit classified the original402 baseline roots by the already-existing byte-content provenance scheme, not by a new compiler/startup/acceptance check. New source-descriptor roots created after that inventory are excluded.

| Baseline402 disposition | Count | Basis |
|---|---:|---|
| Already archived stack artifact roots |4| Previous committed operation |
| Final exact archival candidates |362|361 obsolete byte-addressed single artifacts plus58b6e6c9 retired Source-control test target with no current recipe |
| Preserved mixed roots |5| units+test or libbpf+uapi; no partial-directory guessing |
| Preserved single roots cited by kept metadata |2|0f9dd9ac5068ab93aec01df1ed0f9a02a414425c2dd8937299a1820b4de3a136 and ce5b980737b2f52d9f0f4deee89cfba38db0969762c26bb9ea8bd524611fe704 |
| Preserved warm pointer target |1| a852e846 retained with toolchain-warm-path.txt |
| Preserved kept-result symlink targets |28| Full input/result/build closure audit; retained fixture/compiler aliases remain valid |

The reference audit covered18,685 specified metadata files and102,465 symlinks with zero traversal errors; it refreshed live process and active/queued request references at2026-11-06T01:28:00Z. The two then-active artifact keys were new nonbaseline keys, not candidates. Exact362 keys are the committed LEGACY_KEYS data in retire_toolchains.py; the full classification with artifacts/references is the committed audit data [VTOOLS-legacy-retirement-candidates-20261105.json](VTOOLS-legacy-retirement-candidates-20261105.json). The single Source-control test key is classified by its retired recipe, not falsely called a byte-key match. All removals retain backups and receipt mappings; the script rechecks live use immediately before its fixed selection.

## Identity-order defect found during exact handoff verification

The canonical Git sources and the REPRO frozen source contain identical selected membership:1,405 parent files and6,112 kernel files. Git lists complete relative names in lexical order, but the old fallback sorted Path components. For example, can.h precedes can/bcm.h in Git but follows that directory under Path ordering. This alone produced raw frozen key92307c44cf082970419f311e597f83c3ed6231637112271e112be0d3d5bb1579 instead of canonical8f095c155286eaee1c805e769cd431a5a5b4ae4cc84851cea6461ebcee8ea650. No extra/missing/generated file or compiler-body divergence was found.

The existing key.sources fallback now sorts complete relative POSIX names. Direct recomputation over the actual e75cd frozen bytes yields the original canonical8f095 key. This is an enumeration/descriptor-cache-namespace repair; no verifier/compiler/runtime refusal, catalog, gate or second pipeline is introduced. The existing content-key test node was extended to compare a real Git fixture and its export without.git using the observed can.h/can/bcm.h ordering case. Active REPRO source627c and kernel8c4e remain untouched; its old Python copy may report923 as its cache namespace, which does not imply a second compiler implementation.


## Object-descriptor dependency repair and focused validation

The focused tests exposed a real dependency-graph omission: Ninja compdb keyed the object compilation by a relative path, while its copy command named the same object by an absolute path containing/./. The old traversal failed to connect them and produced an object descriptor with source={} even though the executable descriptor had all three sources. A changed nested header therefore incorrectly reused helper-part.o. The existing SourceKeys now normalizes both graph output keys and object/library dependency arguments relative to the Ninja work directory. Descriptor-cache kind v2 prevents reuse of the old incomplete v1 records. This changes cache dependency identity, not compiler passes, flags, verifier rules or generated-code checks.

The existing fixture now places authored compiler inputs under tools/ like the real profile and delegates the same _build function to temporary local artifacts, so a warmed global cache cannot bypass the intended compilation/mutation observation. All original behavioral assertions remain and no test node was added. Before the graph repair, the corrected fixture showed1failed/1passed; after repair the two focused non-KVM tests passed in4.05s (one existing guest test deselected). An initial run also exposed the obsolete fixture's out-of-profile input and cold-cache assumptions; those failures were not hidden or relabeled as passing. The Git/export identity assertion passes as well.

REPRO50-55 have consumed the ready record and use one exact parent627c/source snapshot e75cd, with kernel8c4e. Existing frozen workers are not interrupted or modified. Their v1 metadata/cache namespace is historical; the metadata fixes on main are forward-only. There is no evidence that the old object-descriptor defect affected the historical accepted A/B receipts, and no acceptance of an unexecuted new version is inferred from these host tests.


## VTOOLS completed execution and live handoff

The source/metadata repair and exact archival selection landed in2693e1d2563c7b23eb1f389ccf912c1621a320fa, pushed through the worktree-preserving integration5041fdc5abadbb06885fd94a386f2ec3d88fa8c1. The foreign tools/aot/export.py draft remained outside this commit. Final focused host validation after all fixture/source changes:2passed,1existing guest test deselected in4.06s. No full make test or extra runtime/verification check was run or added.

The committed operation completed all498 distinct archival paths:32 old profile/source/build directories,100 unused extraction scratch directories, and366 old tool artifact roots. All498 original paths were verified absent and all498 backups present. Of the original402 store roots,366 were retired and36 remain because of kept metadata, mixed content, existing pointer or kept-result symlink references. New descriptor-key artifacts produced by the current campaign were excluded. Seventeen cited private profiles and every kept producer/result/citation remain protected historical evidence, not alternative targets of the selected campaign. The exact removal/restore mapping is the existing VTOOLS-retirement.jsonl; no data was discarded without its backup.

REPRO consumed the handoff: tasks50-55 all name repository627c951ba5f3e6159ef3bab6f787e7bd8eb69d10, kernel8c4e45075c52f4533980ffc1257f278d74049dd6 and shared source snapshot e75cd583e6bc2e5a39d771287c7f698c56aa229a12d88a3bd3dcdf97db96ce80. Canonical normalized compiler key remains8f095c155286eaee1c805e769cd431a5a5b4ae4cc84851cea6461ebcee8ea650 with default flags. It was recomputed from the actual frozen bytes using the repaired path enumeration and matched exactly. The old frozen Python helper may still report92307c... as its descriptor-cache namespace; the precise ordering cause is recorded above. Current workers/snapshots were not patched or restarted. Metadata repairs on main and the selected-source campaign are explicitly distinguished; no unexecuted newer source is claimed to have passed.

The requested one-version rule was already present in AGENTS.md and was not duplicated. This lane's table, plan, implementation, focused tests, archival execution and exact ready note are complete. End-to-end acceptance remains with REPRO: real rung1 A/B first, followed by separately retained later-rung receipts. A running or queued job is not acceptance. A new failure attributable to this lane is repaired forward rather than hidden, reverted or deferred.


## Committed audit artifacts and lane closure

The original Windows temporary reports now reside beside this report, with their original report contents and observation times preserved; Windows BOM/CRLF encoding is normalized to UTF-8/LF for the repository:

| Artifact | Historical scope |
|---|---|
| [Initial version table and plan](VTOOLS-version-report-20261105.md) | Initial read-only analysis, before the operator authorized execution; its approval wording is historical and superseded by the completed execution above |
| [Toolchain store inventory](VTOOLS-store-toolchain-20261105.tsv) | All 402 roots observed at the inventory window; subsequent disposition is recorded above |
| [CMake build roots](VTOOLS-build-roots-20261105.tsv) | 30 observed build roots and source/kernel identities |
| [Private compiler and scratch inventory](VTOOLS-private-and-scratch-20261105.tsv) | 217 observed copies, aliases, fixtures and scratch entries, with citations and initial disposition |
| [Final retirement classification](VTOOLS-legacy-retirement-candidates-20261105.json) | Exact 362 final candidates plus protected references and audit provenance; its original Windows baseline_file records the historical capture location |

The Git/export identity-order repair remains in main at2693e1d2563c7b23eb1f389ccf912c1621a320fa. The selected frozen source normalizes to8f095c155286eaee1c805e769cd431a5a5b4ae4cc84851cea6461ebcee8ea650; old helper92307c is the documented path-ordering observation. No selected source, kernel, compiler flags, running worker or snapshot is changed by this report migration. The ready record retains repository627c951ba5f3e6159ef3bab6f787e7bd8eb69d10/kernel8c4e45075c52f4533980ffc1257f278d74049dd6/default flags. REPRO owns campaign observation and A/B receipts. VTOOLS stops after this committed migration.
