# 论文 12-01 投稿前待办（唯一的一份）

两条 lane 在 Workspace 里按这份做，coordinator 的电脑关机也照常产出（集群 CronJob 每 10 分钟把停掉的 lane 拉起来）。每条写明归谁。做完一项，在该项末尾写"完成 <commit>"，结果放 experiments/，数字写进 coordination.md。

## 优先级（operator 11-23 11:51："是不是绕圈? 最高优先级的是啥, 从论文整体来看"）

1. 第 1 项的运行时部分：一个真正不同的上游实现整体换上去，应用一直在跑，能回滚，测出差别，两个进程跑不同组合。摘要的核心主张只靠这一个结果。现状：ext4 692/692、virtio-net 59/59 已生成，运行时全局发布卡住（virtio 2204/2206 打出第一个 live 标记后超时）。USECASE 的每一轮先做这件事，先 virtio-net（101 个入口），再 ext4；其他项只在队列有空时跑，不占这一轮的思考。 15:45续：2349 AOT实发/回滚795入口+36操作表，应用/四阶段字节/pg_amcheck全0，libbpf18.602615352s；7个零大小.__key导入ENOENT，整体rc-2，仍partial。2348 Native实际BPF__es_tree_search空指针崩溃；2364保留IR实验表明LLVM argpromotion将root指针改成node值，与Native反汇编一致，2365核对现存post-LTO IR；不重编镜像、不重复已知崩溃输入。2355 scoped只有before捕获后180s静默、无guest导出。 15:53续：2365现存Native post-LTO定义直接确认%.0.val与caller移出的load，2366确认shrinker四个__key只作为__percpu_counter_init_many的readnone第五参，Native实际传nonnull poison。下一步复用现有whole-TU投影，通过现有producer做两根Native focused资格验证后再泛化，绝不据此宣称全包成功。
2. 第 15 项：VERIFY 在真实的上游 ext4、virtio-net 包上跑加载器的组合与加载卸载检查，包已经存在。第 19 项按现有数字和写明的未定原因收尾，读取工具不再打磨。
3. 之后才是各 case study 的决定性数字。

## 规则（operator 2026-11-22："不允许改动的不让改, 也不要调优, 只要确保实现正确加上功能一致"）

不允许改动：
- 镜像、内核、Native 一律不重编（"不要重新编译."）。唯一例外：某个组件的新版本，由现有生成器只编这一个组件，和 M10、上游 ext4 版本的做法一样。
- 普查、live、基准测试的设置（预算、并行数、内存、负载参数）。
- 论文的故事：摘要、引言里的主张，case study 列表。要改，先等 operator 一句话。
- docs/design.md、formal/design.md，以及已经发布的各配置六个数。
- 准入路径：加载器检查只报告、不接入 pipeline，等 operator 的话。

不调优：不做性能优化，不为了更好的数去改编译器、verifier、JIT 或工具。只确保实现正确、和 Native 功能一致；结果不对时，按原因修实验工具，冻结的部分不动。

每个作业：make -n 和 worker.log 里的 CC、LD、AR 行数都是 0，并把这个数写进结果。

暂停改论文（operator 11-23 11:24："不需要花时间改论文."）：谁也不改 docs/paper-1201/draft，等 operator 再说。结果只写进实验目录的 analysis.md 和小 CSV，以及本文件各项的进度；numbers.tex 和各节保持原样。各项里"→ 某某段"的论文步骤、第 13 项和第 16–18 项都暂停，实验照常做。

原来的改论文规则（暂停期间不适用）：
- 只改条目指定的那一段、那一个 \todo，其他措辞不动；
- 数字写进 numbers.tex 的宏；
- 用正面表述，不写 not、no、never、without、none、cannot、nothing、rather than、instead of；
- Workspace 里没有 LaTeX，改动只用简单句子和已有的宏，由 coordinator 编译检查。

## USECASE（phobos-vt，隔离镜像，11-22 11:30 起作业在跑）

1. 整个 ext4、整个 virtio-net 换成另一个上游版本的代码（1949、1953 准备，1950–1952 应用），应用一直在跑；测吞吐、延迟、切换停顿，再回滚；两个进程用不同组合。→ eval.tex 组件替换段。进度c3ae75926c：目录发现已改为直接接收子系统根、并行分析地址使用；真实virtio-net小子系统59/59组件全部字段匹配完整目录，0差异，发现144.79s/峰值8.46GiB（旧41709.84s）。确认匹配后才停止2025并保留raw；2051已在142.62s完成858个ext4/page-cache根的692组件目录，继续同一组件准备。组件编译/发布及应用切换结果仍待2051，条目未完成。 续06:03：2051在super.c被函数typedef处理缺陷中止；首个fs_param_is_gid，另6个fs_param_is_*共用fs_param_type，v7.1.8/v7.2-rc1声明相同。修复2e9746f4f0只更新host units提取器及producer失败记录；2073复核全部29单元，先前618产物逐字节一致、super.c也成功。恢复准备2075/trial1795413790263980019已提交，重用692组件目录，镜像/Native/kernel/apps保持原样；失败成员保持显式记录，兄弟单元继续。2075已结束：baseline840/candidate447 entry objects，producer失败2/257组件，全部精确诊断已表列；同源candidate2163复现259失败，证明工具路径缺陷，旧冻结release-limit归因撤回。保留extern源码prototype与恢复两个promoted名字后2166同源失败74、组合618；实际upstream2173产物660、失败74，剩余同源类继续定位，部分包不称整个ext4替换。 续10:14：同源候选2226全692/692组件组合成功、producer失败0，前述残余类均证实为producer缺陷并已统一修复；实际上游2230/trial1795426617920328888继续同一目录打包，尚不称整组件应用切换完成。 续10:58：2241完成实际上游842 entries/0 producer失败，692组件全部产物可用；2230的183项是压缩硬链接SameFileError，已从实际成功codegen记录恢复，未重做C编译。virtio2242为101/101 entry objects、0 producer失败；运行仍有字面量错误重定位/加载错误，诊断与map_create入口ABI修复进行中。 续13:58：virtio40臂结果已推acd954a799；ext4新literal-pool包2308继续，全部692组件完成，当前重新绑定，不把10:49旧preparation当新完成。现有application_cases新增全局视图40231d21fe，服务先暖场，真实发布后才开始LLVM编译及原三服务计时，保持2048MiB/4CPU/原负载；Native2335、AOT2336各after2308。现有network双nginx cgroup/共享ext4盘字节对照已dry-run0并排队2337 after2335、2338 after2336，上游在selected、image在peer；运行结果待收。gzip保留2333/2334/2339/2340全部成功，原始字节保留，磁盘89.55%，记录在ext4-runtime-20261123/retention；镜像/Native/应用未重编、论文未改。 续14:16：2308实际完成（842 entries/842 objects/producer失败0/native exceptions0，47,831,792B）；2335/2336在guest前因switch-prepare和执行共用inputs.json而FileExistsError，原始记录保留。通用准备步骤改用preparation/inputs.json（d26aafacb9/7ee1413e41），原设置不变；新run名先prepare与dry-run0，2341 Native/trial1795443295932672097、2342 AOT/trial1795443296717053718现已真实启动KVM。2337/2338命令和依赖保持原样，待重试全局臂结果再推进；VERIFY capture.md尚未交付，之后的运行再按其实际接口采集，不捏造inventory。 续14:31：2341/2342因console静默600s而incomplete，只有外层map_create holder linked1，无内层事务/应用/完整kernel导出，不能称ext4成功。全部可得serial/输入/命令/收据已推713f479d60；现有global控制器修复发布未进child时clients-go永不释放的问题，另加opt-in串口阶段与原加载日志（仅诊断，镜像/参数不改）。2344Native、2345AOT均先dry-run0；实际已过data-ready/warm-ready并持续加载ext4，未把加载中占位pipeline_bugs当最终失败。2337/2338已DependencyFailed且从未执行，命令/依赖保持原样，待global真实结果后重启原命令；capture.md仍缺。 续14:50：2344/2345完整guest日志确认OOM在发布前杀image-link，最后582/558 trusted、pub0/0、process137；也确认LLVM+三服务组合在BPF释放后仍杀cc1plus，此组合没有有效对照，不作结果。全128文件/臂与失败分析已推c07a04da9c。找到Source记录重复：代表对象211映射写21002行；既有pack路径仅归并完全相同的KOperation记录，保留冲突与顺序。2347全842对象：25,358,540→177,518记录，887,419,377→6,211,590B；映射/其他ELF节/符号差异全0，未编译；2346现有单测通过。数据与每对象比较d7da4e910f。下一次沿用2114/15已发布的libbpf编译+三服务设置（2GiB/4CPU及原服务参数）；holder等编译和所有服务窗口结束才回滚。2348Native/trial1795445363829136881、2349AOT/trial1795445364634281947均先实际prepare/dry-run0后排队，仍待真实发布结果。原2337/38不动，VERIFY capture.md仍未交付。 15:54续：2367复用保留whole-TU LLVM投影、现有producer产2根资格组件成功，新增实占9,170,944B（估96MiB），无C前端/镜像/backend重编。Native真实三服务+libbpf focused命令prepare语法及dry-run均通过，已排队2368/trial1795449140105253077；这不是全包通过。 15:58续：2368 Native两根真实资格验证全通过，2 trusted入口pub/rest、四phase字节与pg_amcheck均0、内核BUG/Oops/OOM0，libbpf17.215468140s；全raw在abi-native-2368。2369已更新既有host Source ABI适配器，2370/trial1795449489987813519独立资格任务验证Native未使用实参替换，冻结kernel/backend/loader不动。 15:59续：2370资格产物1入口成功，Native实测无用参数替换5处（percpu第五参4处+shrinker_alloc格式参1处），无函数名专例；2371/trial1795449541344521299 Native真实三服务+libbpf KVM已prepare/dry-run后提交，待实际加载/字节/回滚，不提前称7个错误已全消除。
2. 真实应用 AOT 对 Native：nginx、PostgreSQL、Redis、编译；交替成对，每组记录主机负载和启动后内存。→ eval.tex 性能一节改写成真实应用（微基准表和帧对齐、PCID 两个 todo 去掉）；eval.tex 和 limits.tex 里"主机负载"那两处 todo。进度 f66439a2ea：1950–1952 各10对已填，逐臂主机/内存表已发布；编译2094十对20次全部成功，真实libbpf/GCC/make，paired耗时比中位1.030368、范围0.917622–1.147454；逐臂host及40份meminfo已发表，指定性能slot已填。完成 e01ae929b6。
3. case study 1：mmap_min_addr 各组，加 init_on_alloc 吞吐（1910–1921）。→ case study 1 段。进度5a6e388212：56个配置boot发布/作用域结果已报（实际trusted load）；1980只更新所需sk_alloc组件，Native2023/AOT2030六个绑定窗口均完整30s、发布恢复各1，中位1414.72/1669.16TPS；AOT启动协调已修正，原失败全保留，指定论文段已填。实际配置仅socket分配路径；Wine2150/51/54–59八boot、16worker、16384值全匹配、操作错误0，scope低地址probe仅selected成功；debug2147/48与2170/71在sh/nginx各镜像实际entry hit，2209 Native实际Linux list checker抓到注入损坏、WARNING且返回false，调试器显式恢复data/return后3应用完成；AOT fault2216及无observer成本臂2212–15 queued，镜像不变。
4. case study 2：五个版本的 verdict（1905、1906 已成功；1907–1909），加编译类负载和服务尾延迟（用 guest 里已有的程序）。→ case study 2 段、safety.tex 里的 verdict todo。进度15503c0456：五版正常verdict全发表，四版accepted/一版stack拒绝，含scalar accepted与另次trusted crash的限制；编译并行服务controls2114/15与logic2121/22全结束，4build有效ELF、服务与integrity全成功；报告compilation-services-20261123及指定slot已填e041b5c002。另2136/37硬件hit实际python3.12 build controller；自主agent工作负载仍open。（coordinator 11-23 09:40，operator 目标第 2 条"真实 agent 加真实负载（编译 Linux、LLVM、npm）一次都没跑"：USECASE 自己当这个 agent。guest 里跑 Linux 子树编译、LLVM 子集编译、npm 测试，agent 做 profile，写新版本的 C，由现有生成器只编这一个组件，先发布到自己的作用域，测完决定保留或撤回。报告任务时间、每个版本运行前第 19 项检查器的结论、旁边服务的尾延迟和数据完整性。工具链和源码按编译负载的数据盘方式提供，镜像不重编。）
5. case study 3：按作用域那组。→ case study 3 段。 进度：2077/trial1795413963418340900独立准备sched/time自身根的同源unroll4作用域control，仅供现有真实ROS2 arm；不称新RT算法，不复用ext4根目录，不重跑micro，2153真实ROS2 process scope十对已结束，514entries发布恢复、实际trusted681/V0，wrapper均1/loader-1/pipeline findings848；target state Native10/10、AOT9/10，19/20总。shared2152首次全局发布后超时、未进应用；故shared-vs-scoped仍open。报告ros2-scoped-20261123、指定slot已填；2196/97单独hardware hit __schedule（DDS线程/ROS2线程），计时不混入。
6. case study 4：先查清 live 1832 替换 map_create 时为何返回 -524；再把修好的 map_create（`case BPF_MAP_TYPE_OPERATIONS:` 加回权限 switch）全局发布到冻结镜像上，然后跑 case study 4。→ case study 4 段。文件部分完成6297fca1af：EINVAL是当前包缺.maps marker造成userspace root0，并非kernel update；现有packager修复后Native2060/2061及AOT2066/2067完成真实三应用、operations发布恢复各1、40句柄快照/38字节比较通过，指定论文slot已纠正。AOT2062 syscall holder诊断成功（重用原单行Source IR，无C重编），正式2066/2067及control2064也全部完成；2070已投影6臂完整应用/host/内存/handle/bytes/control-call数据，全部CC/LD/AR0/0/0。按请求仍open：冻结CONFIG_IO_URING/EBPFOS_PLT未启用，actual BTF context64B缺请求字段，2065未进入guest；同函数体scope control亦不声称gain。2112/2113新路线在真实nginx请求边界移动实际服务线程cgroup，四阶段994872响应字节比较0错；独立硬件witness2117/2118八窗口selected4hit/other0hit、实际nginx、RCX4096。enter/leave中位Native56.35/46.07us、AOT66.65/59.68us；selected完整请求specialized/baseline成本1.672/1.559（无端到端gain），other0.902/0.953。全部结果与指定slot已填9a28f482af/e041b5c002；本条有限实测完成，因果gain不成立。
7. LTP、kselftest 和 Native 对比，同时用 bpf_stats 统计执行过的函数数。→ numbers.tex（LtpIdentical、KselftestIdentical）、覆盖率段。对照与论文完成f65ca35e26（LTP数据e345a1a264）：最终LTP214/214一致（含共同失败/跳过），bpf_stats已启用、完整staticAOT执行总数仍unknown；kselftest1976/reader2016也完成125/125一致（含共同失败/跳过/信号退出）；完整staticAOT执行总数的接口限制已记录，论文覆盖率位置已填。（coordinator 11-23 09:40 重新打开执行计数，operator 目标第 6 条"用内核自带的 bpf_stats 计数，可以不编译就拿到每个函数是否真被执行到"：静态 AOT 定义不经过 bpf_stats。不重编的办法是在宿主机上用 perf kvm 采样 guest 的指令地址，按 AOT vmlinux 的符号表归到函数。在 LTP、kselftest 和真实应用运行期间采样，报告观察到执行过的定义数，作为下界，并写明采样频率和时长。）
8. 负载下反复发布和回滚，检查四条保证：没有操作混用两个版本，另一作用域零次执行，延迟工作都完成。→ M10 段。有限观测已完成（本轮报告m10-final-wording-20261123）：最终c642的1812已有16/16跨发布操作、单一witnessed body且匹配phase、peer执行0、deferred完成、pub/restore1/1；覆盖本条实测要求，保留trusted/有限硬件观测的界限，不再重跑。完成 efaa31d86b。（coordinator 11-23 09:40 重新打开，operator 目标第 11 条"目前只有 M10 的 16 个阶段。需要在负载下高频切换，确认没有任何操作混用两个版本"：用现有生成器编出两个组件版本 A 和 B，各在入口把版本号写进每任务的记录；同一个操作里被换的两个函数，记录的版本必须相同。nginx 和 PostgreSQL 负载下发布、回滚数千次，报告混用次数、另一作用域的执行次数、延迟工作的完成数和切换停顿的分布。）（coordinator 11-23 13:50：宿主机侧准备由 VERIFY 做，包括组件源码、检查器、运行计划和交接文件；生成器和 guest 运行由 USECASE 在 phobos-vt 上跑，一个 Workspace 只放一套镜像。） 15:45续：2350/2351各产2个绑定A/B对象；2356–2359四个真实guest均在trace_printk_fmt缺Native符号处ENOENT、加载0，controller随后KeyError；完整失败记录已导出，未获得2000周期或mixed-op分母。
    VERIFY 宿主机准备完成（1bb96d292e，最终控制1245/trial1795443821733489971，源码0080e0e9ae，133/133通过）：experiments/usecases/component-composition/high-frequency-20261123 已交付 filemap_splice_read→splice_folio_into_pipe 两函数A/B四份源码、现有producer适配、现有库API控制器、任务/队列/timer记录读取器及handoff；计划2000轮发布回滚/4000次policy切换，nginx服务路径配PostgreSQL/peer负载。CC/LD/AR0/0/0，VERIFY未跑producer或guest。实际独立调用入口、混用/peer次数、延迟完成和停顿分布仍由USECASE实跑；计数器保留缺失/丢失与callback决策、全CPU停顿的open边界，不把主机控制当实测完成。
9. 规则 0、1、16 条的代价（真实应用）。→ M10 段的"代价"todo。完成68b38dc88f（数据59bd8d1644）：0/1/16规则×Native/AOT六臂全部结束、102次发布恢复成功；真实应用阶段吞吐与每秒bin尾延迟全保留，共享主机/单次窗口的因果限制已写明。
10. A–F：抽样 2,098 个函数（1937），用直接加载器打开详细日志。→ eval.tex verify 段的 A–F todo。采样与论文记录完成 8e06b96e1e：2098 controls全匹配，2089完整日志、9溢出；A–E已报，冻结verifier无F emitter，F与零A–F记为unknown。
11. 103 对真实修复前后的函数在最终 verifier 上的判定。→ 恢复 eval.tex 里被注释掉的那段，填入最终计数。完成 8e06b96e1e（206版本位全表，168实际TU variants，导入/未完成/缺输入保留unknown）。
12. 反汇编核对（1961 已成功）：普通调用仍是直接调用，系统调用分派走 per-task 表。→ scope.tex"代价"段的 todo。完成 f66439a2ea（1961 静态反汇编；范围为列出的普通路径与实际 per-task 分派指令）。
13. （coordinator 11-23 09:25：开头和引言只写每个 case study 的决定性数字；case 3 的关节状态 19/20 留在 case 3 段里，等控制环延迟对周期的结果再写进开头和引言。）五个 case study 开头和引言里"每个 case study 一个结果"的 todo，在第 3–6 项完成后填。当前已填1/2/4/5已有数字（7boot、4accepted/1refused、38bytes、1368/2218份额），ROS2 opening/intro已填19/20目标state，shared-vs-scoped比较继续open，其余真实应用位置继续保留，未将静态份额写成container执行。case study 2 在开头和引言里的结果，等第 19 项检查器的数字再填（coordinator 11-23 07:00：四个改动版本被普通 verifier 接受，正是第 19 项要解决的问题，先不写进引言）。
20. case study 5 的运行组（coordinator 11-23 09:40，operator 目标第 2 条"5 verified 视图：只有路径上的 verified 份额 61.7%；漏洞那组和 gVisor/VM 对比跑不起来"）：容器在 verified 视图里（只把 verified 版本发布到它的作用域）和视图外各跑一组，旁边跑可信服务，和 native 对比。报告容器的开销、可信服务相对 native 的性能，以及已知缺陷复现程序在视图内外的结果；复现程序只用镜像里确实存在的函数。gVisor 和 VM 对照按编译负载的数据盘方式提供，镜像不重编。→ case study 5 段。（coordinator 11-23 13:50：宿主机侧准备由 VERIFY 做，包括组件源码、检查器、运行计划和交接文件；生成器和 guest 运行由 USECASE 在 phobos-vt 上跑，一个 Workspace 只放一套镜像。） 15:45续：2352数据准备1368请求/1plan完成；2360 Native容器臂已成功、overlay及文件copy-up/mmap/完整字节检查0，2361 AOT外臂结束，2362 census-view内臂运行中。已保留archive只含mremap_vdso候选，另5个candidate可执行输入缺失；历史census标签不冒充runtime verified。 15:53续：2360–2362三臂实际全结束、overlay/copy-up/mmap/完整字节一致；内臂1368trusted加载、1334入口发布及回滚、错误0。mremap虽rc0但TAP因smaps缺失SKIP，另外5个reproducer可执行文件缺失，未有漏洞复现/阻断数字。单窗口三服务吞吐/尾延迟与host-load均在phobos exports，仅诊断，非paired开销。

    VERIFY 宿主机准备完成（0080e0e9ae）：experiments/case5-verified-view/view-20261123 已交付实际1368/2218 verified定义请求、716 trusted/134 unknown/206 absent排除表，Native/outside/scoped三臂计划及handoff。1242实际数据准备rc0；最终1245主机控制133/133，均CC/LD/AR0/0/0。六个selftest/公开复现候选的14条函数记录均在compiled image，只有ovl_mmap一条在所请求视图，未把历史缺陷当本内核漏洞。现有--verified-only无强制语义、普通加载实际trusted且未替换调用保留baseline，因此完整verified-only隔离仍open；返回实际可绑定入口/flags、容器和peer性能、已有复现程序结果，不重编来填缺失输入。guest/producer未在VERIFY运行，条目整体仍OPEN，论文暂停。

## VERIFY（will，11-22 10:35 起）

14. 加载器里的组合与加载卸载检查，做成独立的检查步骤，只报告：
    - 组合五条：依赖闭包、共享效果、共享不变量、布局、层级；
    - 加载卸载五条：只在操作边界切换、卸载前排空、提供者在依赖者之后卸载、逆操作和回滚状态、入口始终可运行。

    全新组件对照镜像里声明的契约；有旧版本时，再和旧版本比较。完成 eda7f0eae7（独立报告工具；job 1169：49/49 主机控制通过，make -n 与 worker 的 CC/LD/AR 都为 0/0/0；作业提交时的代码为 rebase 前 1bd5de0a1e）。保留收据读取补充完成 ab88255508，结果 e6b6256bbc（测试提交为rebase前ef920de28a）：job1170 控制59/59，含包/批次对应、失败恢复、入口数量与负面verifier记录，仍为同一个pytest条目；新增入口仅用于独立报告，pipeline保持原样。
15. 把运行命令交给 USECASE，在真实版本上跑：整个 ext4/virtio-net 上游版本、M10 四个组件、case study 2 五个版本、修好的 map_create。→ safety.tex 里"改动版本"那段，写每个版本满足哪几条。 15:45续：2353/2354 Native/AOT真实virtio接口before/live/rollback已导出，96入口+6操作表发布/回滚、4000keys一致；读记录536/539，错误7/8如实保留。retained-packages含真实virtio/ext4 maps全部所指文件及transport.csv。完整内部引用/逆向journal/一致快照仍未观测，等VERIFY消费，未擅称解除80个义务。

    实际整包读取完成：USECASE2323/trial1795437426124078521（源码981e878be4）已按交接命令读取virtio101/ext4 842实际producer entries，Native/AOT×publish/unlink八报告共0 discharged/80 open，精确原因全部保留于phobos-2323/report；VERIFY已读全部输入/报告并在analysis.md、review.csv逐义务归因。20份随后virtio事务各96/96入口、6/6operations、101trusted，另五个init/hotplug未绑定，不能代替101整包可用性或完整current binding/queued/ref/布局/回滚状态证明。此有限独立报告步骤完成，不重复运行同一未知state；论文步骤暂停。按13:50分工继续条目8/20宿主机准备。

    VERIFY已消费5fc63ccdd6并重跑2353/2354实际virtio捕获：captured-review-20261123，1247/trial1795449247137333723（源码800192799b）rc0，Native/AOT×publish/unlink四报告各0 discharged/10 open，共0/40，逐义务理由和确切缺失记录见analysis.md、missing-records.csv及report。实际48文本入口+48 table-only、6表发布恢复、101候选trusted；rollback后各49程序行，后续ID查询96存在/5ENOENT，不等于引用排空。新增记录支持有限事务事实；完整依赖/类型闭包、共享效果/契约、prepare/commit一致快照、操作/回调决策和逆向journal仍缺。另精确列明未dump的link-owned operations maps（Native21/22/32/65/112/121，AOT22/23/33/66/113/122）、scope文件缺失和AOT rollback map123错误；未将主机结果矛盾的baseline_only标签当发布证据。ext4 2355缺live/export、2348故障及2349部分结果保持单列。本轮CC/LD/AR0/0/0，无新guest/producer、无检查器/镜像/pipeline/论文修改，不重复跑同一不完整state。

    14:05采集说明已交付USECASE：experiments/obligations/loader-side/upstream-20261123/capture.md，优先于8/20运行。逐项列明before/live（即before unlink）/rollback时读取的冻结bpftool、loader事务、fdinfo、cgroup、程序/实际map、BTF与引用接口及文件名，再交付现有publish/unlink package+state两输入。源码核对确认entry target/program/revision和rule epoch可读，完整内部inverse journal、decision/provider引用与prepare/commit一致快照未导出；保留精确缺失原因，不从空输出捏造complete。仅文档，CC/LD/AR0/0/0，不加镜像内容、不编译、不改pipeline或论文。

    11:51优先级已执行：条目19按41ddf9dc73现有结果收尾，停止读取工具打磨和其额外metadata请求；转本项。真实virtio-net→ext4八个Native/AOT×publish/unlink两输入配置已具体化在experiments/obligations/loader-side/upstream-20261123，引用现有candidate files.json（virtio101、ext4-2241 842 entries），CLI dry-run rc0、CC/LD/AR0/0/0，不重编/不跑producer。绑定状态尚未传到VERIFY，配置明确保留未知，不捏造snapshot/complete/空队列；USECASE在实际包处读取已有rules/entries/providers/journals，运行现有独立obligations命令并通过Git交回报告及消耗的地图/状态。部分挂起的virtio live不作整包成功收据。具体命令及资料边界见该目录handoff.md。本地无phobos实际maps，未称八份报告已执行。论文及numbers按11:24暂停。

    新交付41b5373f5e已读：virtio2286包101 entries，2294Native/2295AOT各加载101trusted，发布恢复96entries/6operations，pub/restore错误0；unpublished.csv明确五个hotplug/init目标不驻留。只作96项事务证据，不提升成101整包入口可用性。交付中缺所称完整tx-1-1.json.gz及producer image.tsv/maps，已在同一handoff请求随实际独立报告交回，包含inverse/binding记录与真实trusted tier，未将per-function verified标签当普通verifier结论。

    进度：命令与输入格式已交付（verifier/tools/componentizer/effects/loader.md，experiments/obligations/loader-side/config.json）。保留证据修正完成 e6b6256bbc（实现 ab88255508，测试为rebase前ef920de28a）：逐版读取 M10 1812、case2 1814/1815/1833/1861–1863 与普通 verifier1905–1909、map_create2018–2021/2034–2037 的已提交记录及 producer/BTF 信息。原28份报告保留，修正报告在 retained-review-20261123：M10 16份为8 discharged/152 open，case2 10份为8/92，map_create 2份为4/16；总计20 discharged/260 open，54个协议/判定子前提discharged，另有2个frame-overrun代码判定refuted（完整scope策略义务仍open）。每版十项义务均列出具体缺失记录；M10右侧baseline与candidate对应问题单列。job1170主机控制59/59、job1171重算28份均rc0；make -n及两worker CC/LD/AR均0/0/0。指定 safety 段及 numbers.tex 已按此修正。条目15保留证据部分完成；整项仍OPEN，仅余整个ext4/virtio-net实际报告。STOP。

19. 放宽只给原函数（operator 11-23："verifier 放过了 4 个注入的错误版本……我觉得我们是不是得有一些边界的约定和标记什么的?"，"通过 aoontation 保证一些放宽对源码合理但是新的实际上并不放宽? 无论如何不能重新编译."）。做成独立检查步骤，只报告，不接入 pipeline。什么都不重编，也不跑 producer，输入全部是已保留的对象。

    按operator11:51优先级收尾，完成41ddf9dc73（batched-review-1135）。147重放已合并，稳定variant而非guest本地编号对应，旧观察保留：168 direct为20verified/62rejected/62infra/24incomplete；site-policy10accepted/95rejected/63open，后修复84为0/48/36。95拒绝为62direct普通拒绝、31普通control拒绝、2前提发现；新入口域A与新增rel_deadline写都未定位上游功能bug。实际原子lock拼写/位移空debug/嵌套call坐标/未知旧写地址匹配限制已修；合法12/11/5、case2原2accepted/改10rejected、self2274新2098accepted均保留。job1239控制123/123、1238完整103行表均rc0，CC/LD/AR0/0/0。103对主类1observed-zero/49缺normalized body/30修复行对应open/1source0 A/22缺new输入，具体missing record全在real-fixes/fix_pairs.csv；106行TU细表保留所有拒绝前缀注记。provider2275已verified，但BTF仍缺inet_sock，inline参数/guards对应仍open，已删除“原provider未到”这一旧原因。Linux-bug回答以此有限证据为界，102open不当作无bug/0变化。后续读取工具打磨及30项metadata导出取消，转第15项真实整包；论文不改。

    11:15交付的有限复核完成2bad6a6d58（followup-review-1115；源码14b7906785，job1226控制121/121、1225报告168份均rc0，CC/LD/AR0/0/0）。三组成功反向projection与producer源码逐hunk完整上下文对应，区分实际编译行号和历史fix行号：__sched_fork新增rel_deadline在PC9，note增减0；get_data旧PC53/1306、新PC65–68/1322均到修复行，两hunk前缀对应，但双方唯一A注记PC0/source0，完整note delta仍open；a9a532是bpf_bprintf_prepare（此前handoff误标prep_new_page），旧PC64/helpers.c848到首个改动条件后R2 mem_or_null拒绝，新侧.str.9291导入-2、processed0，缺normalized body，后续hunk未配对。103对仍1个observed-zero/102open，不把source0或缺体当0变化。单独交付的kernel/partial CSV与串口archive逐字节一致：真实修复普通20完成/3开始未完/145未开始（缺148收据），direct147 incomplete；137为exporter退出码；合法Native12完成/2开始未完，OOM分别8/3次。每项完整阶段、普通收据与direct状态在termination_versions.csv。16个direct infrastructure与22个缺new输入单列，不混入147重放。按operator11:24指示，本轮仅实验报告和本项进度，论文段/numbers.tex均保持原样。下一输入为USECASE2261–2273的147项分批重放及2274/2275，交付后续103对逐点比较和Linux-bug有限结论；此有限工作完成，STOP。

    09:00批次复核已落地：结果7939f3ff83（corrected-0900及field-prefix-1213）。原11拒绝/7open的18项逐项列站点、普通规则/契约和原因；修正PC100截断、atomic64/扩展寄存器、原体已消除效果仍阻塞新体、缺失原写集合被误当新写等匹配限制。最终合法28项12accepted/11rejected/5open，其中14个changed为2/9/3；11拒绝拆成9个普通verifier拒绝、2个M10filemap真实引用次序变化，后者明确报告所需新契约而不授予例外。2098self保留为accepted原始控制，case2回归仍2个original accepted/10个changed rejected；119主机控制通过，worker/make-n CC/LD/AR0/0/0。真实修复guest从串口tar恢复kernel.log和20份普通完成收据：8次OOM kill，slab约5.67GiB；137是退出码，147是direct缺失数量。84个fixed variants为0accepted/1新增字段契约发现/83open；103对中1对通过BTF完整字段/字面量/实际访问锚点达到修复行（__sched_fork，说明新增/消失均0），另102对有明确缺记录/未到达/源码对应限制。指定safety Changed versions与case2 verdict句已按有限结果及open范围填写，数字全进numbers.tex。09:00所要求的这批归因、匹配修正、前缀处理与论文报告完成；更完整的inet provider/投影记录及额外self重读在review-next-handoff.md，交付后可收窄open行，未计作已执行。条目19的保留数据报告完成，完整修复对逐点覆盖仍保留open。

    进度：逐点比较、栈字节初始化、F冻结源码核查及首张外部filemap边界表已完成，结果9e8906c588；作业1184控制107/107，1185读取12份实际记录均rc0（测试源码09f5c5724b为rebase前，CC/LD/AR0/0/0）。(a)两镜像一致：original-self各accepted，五个changed各rejected；其中四个普通verifier接受的包获得源码契约发现，frame沿用普通control -13（verbose ENOSPC保留）。逐站点42项及open原因已发表。实际产物修正：uninit-slot栈读均初始化，其拒绝来自共同agent基底的reload-before-reference，不能计为检出了未初始化读；memerr/scalar也共用该重排。指定safety段和case2 verdict句通过numbers.tex填写实际数字。(b)2098自比较、M10/两case1/map_create合法版本及(c)103真实修复对仍OPEN；retained handoff及legitimate-config已交付4aa2e90099。整项19仍OPEN。
    后续工具完成d5964c8108：2098原函数自比较入口、7函数外部源码边界表、retained real-fix请求选择与逐点差分读取；1192控制113/113，1191实际12记录回归的状态与拒绝类别均和1185一致，所有worker/make-n CC/LD/AR0/0/0。对应self-config、legitimate-config/review、real-fixes-config/review及精确数据路径在同目录handoff.md。只有(b)/(c)实际保留输入结果尚待Git交付；未把工具完成当作这些数字完成。USECASE 11-23 08:46：dry-run后已分别提交2181 original-self host、2182/2183 legitimate Native/AOT、2184 real-fix Native first，无producer；已导出self-phobos-2188、legitimate-phobos-20261123、real-fixes-phobos-20261123完整证据与build计数。self2188=2098accepted；legitimate28比较10accepted/11rejected/7open；realfix Native168variants=2accepted/2rejected/164open，内层137/147normal incomplete、103pair note-delta全open。外层队列rc0不当完整载入成功，VERIFY需消费解释；分析2192/93、transport2194/95全CC/LD/AR0。 续11:16：83dacbb133/f468fcc76a已交付3份原始projection/current-admission/change.patch及两个Native guest完整kernel.log、normal .loads CSV、launchrc和inet_init_ehash_secret原对象/BTF。仅147个direct incomplete条目拆成13guest（12×12+3），独立dry-run后作业2261–2273，每guest仍6144MiB/4vCPU/4load-workers/60CPU/log15/16MiB；2098原对象host回归2274和单provider normal replay2275也已提交。split精确选择与每条源id在oom-split-20261123/selection.json，任务/trial见jobs.json。条目仍OPEN，完成收据随后交付。
    - 事实：case study 2 被放过的四个版本，各自去掉了原函数的一个前提：
      - 内存错误版删掉 `xa_is_value` 判断；
      - 标量版把值条目当指针解引用；
      - 未初始化版读了没写过的栈槽；
      - 逻辑错误版把 `xas_reload` 复查挪到 `folio_try_get` 之前。

      原函数里这些前提成立，所以对原函数放宽是合理的；新版本继承了放宽，却没有继承前提。
    - 逐点来源：
      - 冻结 verifier 在 log level 15 下逐条写出 "relies on verifier option A–D"（verifier.c）和 E 的说明（states.c）。
      - 原函数和新版本各做一次 verify-only 加载（方法同 experiments/verifier/census-option-reliance-20261122），把每条说明对到指令、源码行和 BTF 访问路径。
      - 新版本的每条说明，都要在原函数里找到同一位置、同一访问路径、同样守卫条件下的对应说明；对应不上的位置按 stock 规则处理，记为检查器拒绝，并写明是哪条放宽、哪一行。
    - F：先查证冻结内核是否按 bpf_ebpfos_field_access 声明逐字段检查写入。
      - 如果是，新版本只声明原函数源码写过的字段，由内核自己执行；
      - 如果不是，由检查器从字节码算出写集合，和原函数比较。
    - 未初始化栈：privileged 加载时，stock verifier 允许读未初始化的栈（allow_uninit_stack）。检查器在字节码上做栈槽初始化分析，新版本里出现原函数没有的未初始化读，记为拒绝。
    - 边界约定（标记）：
      - 每个函数一张约定表，放在镜像之外的数据文件里，内容包括：参数和返回值的非空、值条目标记、引用获取与释放的配对（如 folio_try_get / folio_put）、E 依赖的重试协议、可写的共享数据。
      - 来源是原镜像的 verifier 记录，以及 Linux 源码里已有的标注（__rcu、__must_hold、__acquires、__releases、__counted_by、lockdep_assert_held 等）；只读源码，不重编。
      - 新版本要满足约定表；新版本要改约定，必须显式写一条新约定，由检查器报告。
    - 判定数字：
      - (a) case study 2 五个版本，各自的检查器结论；
      - (b) 误拒，分别数出多少通过：原函数对自己（census 抽样 2,098 个）、M10 四个组件、case study 1 的 cap_mmap_addr 和 sk_alloc 版本、修好的 map_create、真实修复对里的修复后版本（以修复前版本为原函数）；
      - (c) 逻辑错误：只有破坏了约定表里的协议或引用配对才会被拦住，按实际结果写。
    - Linux bug（operator："我们自己在 verify 的时候会发现 linux 内核的 bug 吗?"）：在真实修复对上比较修复前后的逐点说明，数出修复改动的行上有说明出现或消失的对数，再写出这些位置各是什么。
    - 论文：safety.tex 里"改动版本"那一段和 case study 2 的 verdict 句，写入检查器的数字，数字进 numbers.tex。

## coordinator

16. 摘要、引言的措辞（operator 11-23："干嘛等我/??"，coordinator 自己定）：
    - 按文件、按请求切换：保留这个主张，由第 6 项把 case study 4 做完（USECASE 第一优先）；
    - "未修改的 Linux C" 改为"除一小份补丁外，每个函数体都是 Linux 原样"，完成 d9911fbc61；
    - verified 份额注明是在每个函数的预算之内，完成 d9911fbc61；option A 改为"普通加载，和 native 一样"，完成 d9911fbc61。
17. 结论按最终结果改写：233042719c 已写入隔离镜像的最终份额、LTP/kselftest、真实应用代价和 loader 检查；条目 1 与 case study 结果落地后补最后一句。
18. 最终检查：0 个 \todo、页数、参考文献、图表、编译干净，推送。

- USECASE 11-23 11:35Z，item19：2261–2275全部队列Success，完整交付 experiments/obligations/site-provenance-20261123/oom-split-20261123/delivery。147项分13guest（12×12+3），direct结果16 verified/61 rejected/46 load_infrastructure/24 incomplete；batch03/05仍有OOM，未完成不算拒绝。provider正常log15 verified；原始self2098/2098 accepted。原始请求/receipt/worker、全部内核日志、普通回执、exact buffers/BTF和captured logs已输Git，worker CC/LD/AR全部0/0/0；host运输2276–2280。VERIFY可消费，分析归VERIFY，paper暂停；接着item1。

- USECASE 11-23 11:41Z，item1/5：新Source字面量被storage adapter误转.ksyms，复用packager现有constant-pool策略修复；2282保留virtio输入3字面量对照，原错误2→0。2281仅host Source adapter 1CXX+sharedlink，镜像/Native/backend不动；virtio upstream整包重试2286。map_create原Source3参数与image2不符，host adapter2287消费额外definition witness后2288实际仅map_create 3→2，未编C；Native完整loop加载诊断2289已dryrun/queue。报告experiments/final-real-applications/storage-adapter-20261123；运行结果待实测，paper不动。

- USECASE 11-23 12:10Z，item1：virtio2286上游101产物/0 producer失败；2294/2295两镜像均trusted101、publish/restore96/96、operations6/6、pipeline0，HTTP142578/132292请求和各4000 Redis键检查0错，5个无resident binding入口列明，不声称101全发布。报告virtio-literals-20261123已推41b5373f5e；QMP诊断窗口非隔离切换停顿。两进程candidate/baseline分组合2313/2314已dryrun/queue。ext4旧2299因新增retention参数漏传NameError被停止，raw保留、孤儿PGID1656419 TERM；磁盘最高观察90.000071%。已修复转发、压缩保留unused IR与unbound objects，2306/2307既有测试节点各1pass；2308同目录重试并逐单元压缩，不重编image/Native/backend。
- USECASE 11-23 12:10Z，item4：真实guest输入/runner对照4ef51b8210，Linux libapi Native2293=0.391420s、LLVMCore Native2291=110.133536s与AOT2303=95.722861s，ELF均通过；不是alternating pairs，不推断gain。npm2297完整上游测试4207pass/1fail/2skip，失败为pack.js one-workspace访问registry EAI_AGAIN；不删测试。编码agent版本/前置独立检查和旁路服务仍待执行，未称item4完成。
- USECASE 11-23 12:10Z，item7：4ef51b8210交付executed-llvm-20261123。2303在95.713s窗口按每100次kvm_exit的guest_rip采样，1599204样本，AOT vmlinux映射996不同函数起始地址、unmapped900424，slide0；仅exit偏置下界，非六数分子。PMU2298的385条全是host vmx_vmexit/K，2302改报guest计数unknown。LTP/kselftest/其他实用程序采样仍待做。
- USECASE 11-23 12:10Z，item5：2288实际map_create仅3→2，2289 bulk loop仍在应用启动前__rmqueue_pcplist NULL/list-poison，不能当ABI修复解决或干净RT时延。结果已补storage-adapter-20261123；优先item1后继续定位。paper暂停，wait-job空，item8/20等仍有工作。

- USECASE 11-23 12:50Z，最高优先级item1：更正2294/2295的并发流量结论，原timeline全部before，live在30s客户端窗以后；pub/rollback本身成功，但旧吞吐不是live性能。新窗口在live后固定测30s，请求从cold前持续到rollback后，常驻参数不变。Native一对pilot2322已成功：90 live bins、96/96 entries、6/6 operations、0 findings、4000键匹配，rollback后HTTP selected/peer14794/15493、Redis18566次；pilot数据24df2a0361。正式各10对已dryrun/queue：Native2324/trial1795437921753193887、AOT2325/trial1795437922538605939（after2324，串行）；保留迟完成，不删慢请求，输出RPS/p99/完整窗口响应间隔和link syscall walltime。5项binding-surface.csv已列：3CPU callback实际Native ELF/BTF resident但catalog未给entry binding，2init；不称涵盖CPU-hotplug/初始化全调用面。ext4准备2308按当前顺序暂停，真实child PGID1693354也SIGSTOP，待此轮pair结束后继续。
- USECASE 11-23 12:50Z，item15队列填充2323已完成并交付phobos-2323：8实际package/state组合、80 open（缺完整状态/契约），没有捏造inventory。实际producer maps/image.tsv/operations/entries与全部report、consumed package/state、request/receipt/worker一起入Git，worker CC/LD/AR0；不接pipeline。item19按已有数字结束，不继续打磨读取器。paper不动。

- USECASE 11-23 13:40Z，item1 virtio实测差异完成：2324 Native/2325 AOT各10对，40臂全rc0、20对clean，20次upstream各96/96 entry与6/6ops、trusted101、pipeline/pub/rest error0；40臂各4000键匹配，HTTP字节/连接0错，全部upstream有30s live和回滚后继续请求。选定HTTP吞吐paired median upstream/image Native0.982530/AOT0.994968，p99比1.030183/0.992977；Redis吞吐0.984461/0.989753。发布syscall wall中位Native17765.3215ms/AOT52.595ms，close0.006/0.007ms，不等于全CPU暂停；完整切换窗口selected响应gap中位237.8863/219.3717ms含cold/暖场，独立暂停unknown。报告experiments/final-real-applications/virtio-ten-pairs-20261123，全部40臂/20pair/原tx、host/memory均保留；不宣称gain，5项调用面限制明确。下一步恢复2308和ext4运行，paper不动。
