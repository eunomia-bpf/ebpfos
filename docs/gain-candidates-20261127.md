# 真实应用收益候选：非 eBPF 的内核改动

2026-11-27，USECASE。依据协调者18:58/18:59 UTC转达的 operator 原话，所有以 eBPF 实现的工作均为反例，不作为候选来源。调度、页缓存、预读和 fault 策略不在此次范围。这里只检索论文、补丁和当前源码；没有为这些候选编译、启动或测量。协调者先选，再实施。已经获准的 Redis GET 五对2097独立继续，不从文献最大倍数推导其收益。

## 排序及可以承诺的证据

排序综合应用匹配、原始端到端证据和实现代价，是定性预期，不是本机预测数值。当前256B Redis、loopback、4vCPU的结果不能套用大消息、64核或WAN实验。下表保留收益很大但需较大组件改动的路线，避免把已有挂钩能力包装成新机制。

|顺序|内核改动及来源|原来源实测，非本系统结果|这里的应用和预期|发布作用域|
|---|---|---|---|---|
|1|SMC intra-OS共享DMB/发送缓冲别名，2024 netdev RFC v5|8核VM中Redis GET 88790.23→117474.30 req/s（+32.31%），nginx 161665.67→244272.41（+51.10%）；原Redis测试1024B、200连接|Redis/nginx的同机通信最直接；需要完整传输组件，不是把转发程序换个名字|同一服务及其配对客户端的连接对象；不能仅绑定一个IRQ当前任务|
|2|Copier异步内核拷贝服务，SOSP2025|Redis6.2.14、8个closed-loop客户端、1–256KiB：GET吞吐+4.2%–32.0%，GET平均延迟降4.2%–42.5%，p99降5.59%–47.8%|大值Redis/nginx代理数据路径；256B收益未给出，不能外推。整套方案还改应用，内核子集需单独划定|选中服务的send/recv和copy任务及所持用户页|
|3|UKL syscall/VFS深层shortcut，EuroSys2023|Redis/memtier端到端吞吐+26%，p99降22%；普通UKL本身只有约1.6%吞吐收益|Redis小请求符合开销形态；+26%含特权级/库重链等组合，不能全部归给一个C函数shortcut|Redis进程的syscall/文件描述符路径，其他进程保留原路径|
|4|SMC空闲buffer descriptor索引，2024 netdev补丁讨论；依赖1|nginx Connection:close、200连接、16线程：12040.12→18666.69req/s，约+55.0%；这是SMC基线上的增益|连接频繁建立时有希望；不是在普通TCP上直接增加55%，也不能与1的数字相乘|选定SMC link-group的缓冲池及其释放/复用闭包|
|5|TCP大receive queue的collapse选择，Cloudflare2022私有内核补丁|121/282ms公网链路上组合改动276→6600、120→3800Mbps（24×/32×）；并非独立collapse补丁的应用吞吐收益|nginx/WAN代理候选；当前本地小GET不匹配，不能为追该数改现有基准|所选连接的receive queue/内存回收路径，保留其他连接原行为|

## 1. SMC loopback：替换内核传输缓冲所有权

来源是作者发到netdev的[完整RFC v5](https://lkml.rescloud.iu.edu/hypermail/linux/kernel/2403.3/00115.html)及[含实测表的v4](https://lists.openwall.net/linux-kernel/2024/03/17/52)，使用smc_run，机制不是eBPF。DMB由loopback-ISM创建，发送端描述符直接引用对端DMB，免去sndbuf→DMB复制；包含注册、握手、发送及关闭寿命，不只是提前解析GET。

拟变更闭包为`net/smc/smc_loopback.c`中的设备/DMB操作、`smc_sendmsg`/`smc_recvmsg`、`smc_tx_sendmsg`/接收路径，以及`smc_buf_create`/`smc_buf_unuse`和关闭回收。具体入口应从选定patch版本确定，不将这些宿主入口都说成已经可发布。pinned源码无`smc_loopback.c`，所以现有镜像不是只差打开一个开关；需要通过系统自己的组件替换补齐闭包，不能要求第二套内核或新镜像来绕过。

最近的eBPF反例是SOCKMAP/SK_MSG：它已经能绕过部分socket转发路径，单纯“同机绕栈更快”不能算本系统独有。区别必须落在SMC-D握手、DMB别名、引用/释放、协议构造及撤回的完整语义。现有[SOCKMAP接口](https://docs.kernel.org/bpf/map_sockmap.html)提供parser/verdict/redirect，没有创建SMC-D DMB或替换其描述符池实现的挂钩；[SK_LOOKUP](https://docs.kernel.org/bpf/prog_sk_lookup.html)选现有监听socket，也不改已建立连接的传输实现。这是接口边界判断，不是对所有未来eBPF接口的断言。

## 2. Copier：用户页与内核IO之间的异步copy服务

[作者论文](https://ipads.se.sjtu.edu.cn/zh/publications/sosp25-he.pdf)§6.2.1/Fig.11给出表中Redis结果；[官方artifact](https://github.com/SJTU-IPADS/copier)分别提供kernel-send、kernel-recv01等分支。它用异步copy队列、细粒度完成状态和copy-use同步来重叠拷贝与计算，非eBPF实现。不能把“最高1.8×延迟加速”写成“吞吐1.8×”。论文也报告资源全部用满时Redis8/16KiB吞吐下降4.3%/6.5%，不能只摘最大正收益。

内核移植落点推断为`tcp_sendmsg_locked`/`tcp_recvmsg_locked`、`copy_from_iter`/`copy_to_iter`及它们的usercopy/page引用、完成和取消路径；论文应用层还有37LOC Redis改动。完整端到端数字不是“只换这两个内核函数”的证据。当前应用不修改时，应由协调者选择能在内核原有同步语义内成立的子集，不能先增加新用户API或改值大小后称复现。

最接近的eBPF反例为KFlex和SK_MSG数据改写：扩展私有内存/包数据访问不等于可改变任意Linux usercopy的完成时点、保留用户页寿命并让后续消费者等待同一copy任务。需要改变现有copy调用者和完成协议，而不是挂一个追踪或消息verdict。作用域必须包含选中服务、copy描述符及它持有的页，不能让服务退出后留下后台写入。此处只取IO-copy机制；CoW/page-fault优化不在候选范围。

## 3. UKL：把选定系统调用接到更深的内核入口

来源为作者[EuroSys2023论文页](https://cpslab.bu.edu/papers/unikernel-linux-ukl-eurosys-2023)、[论文全文](https://arxiv.org/pdf/2206.00789)和[作者性能图](https://research.redhat.com/wp-content/uploads/2022/09/8-Unikernel-Linux.pdf)。论文Redis结果区分普通UKL、entry/exit bypass和直接TCP shortcut；26%来自组合版本。这里的候选是可作用域化的内核路径替换，而不是默认让应用取得内核特权。

原方案跨越x86 syscall entry/exit、`ksys_read`/`ksys_write`、VFS/socket分派及`tcp_recvmsg`/`tcp_sendmsg`，并改内核/glibc链接。对本系统提出的C组件落点是`__x64_sys_read`/`__x64_sys_write`至`sock_read_iter`/`sock_write_iter`和TCP入口之间的专用闭包；这只是移植落点推断，未证明保留全部UKL收益。完整UKL仍需当前任务不允许的重链/entry变更，不自动纳入实施。

最近反例BMC/Electrode已经证明把用户协议逻辑前移可获益；候选必须替换syscall/VFS分派本身，而不是又加一份用户协议缓存。普通XDP/SK_MSG在事件到达时运行，不能把未修改应用的`syscall/sysret`改成直接函数调用；LSM可作访问控制，也不实现新的读写数据路径。绑定Redis进程及其真实文件/socket对象，不全局跳过权限、信号或恢复逻辑。

## 4. SMC descriptor池：有完整线程讨论的小型实现差量

[原补丁及维护者回复](https://lkml.iu.edu/hypermail/linux/kernel/2411.0/04948.html)给出200/1000条活跃link时`smc_buf_get_slot`从5/30µs降到约100ns，以及nginx各线程数的完整表。做法是让空闲descriptor进入独立无锁链表，获取不再遍历全部descriptor；不是改调度/页缓存策略。

修改`smc_buf_get_slot`、`smc_buf_unuse`/`smcr_buf_unuse`、`smc_lgr_create`及结构中的free-list。最近的SK_MSG/SOCKMAP反例只引用已存在socket，不提供重写SMC native descriptor复用/销毁算法的接口。eBPF私有map缓存一个指针不会替代原池并发所有权协议。源码已有SMC buffer函数但没有loopback设备，故它是1的后续组件差量；还要核对当前函数是否已经有等价索引，不能再跑已有优化。与1的收益不能相乘。

## 5. TCP collapse：有明确吞吐/尾延迟取舍的私有内核差量

[作者部署报告](https://blog.cloudflare.com/optimizing-tcp-for-high-throughput-and-low-latency)与[原始patch](https://raw.githubusercontent.com/cloudflare/linux/master/patches/0014-add-a-sysctl-to-enable-disable-tcp_collapse-logic.patch)。生产报告24×/32×来自接收/发送buffer、窗口和collapse等组合配置；不能归因给53行patch，更不能称为Redis/nginx应用RPS。patch把大queue的collapse变成丢弃/重传，保留小queue合并；默认0保留原行为，明确以丢包取舍避免长合并停顿。未找到维护者已正式拒绝的证据，不编造rejected状态。

关键函数`tcp_prune_queue`、`tcp_collapse`、out-of-order清理及内存记账，拟只替换选中nginx连接的接收队列算法，不改全机sysctl。最近反例Syrup/sock_ops可以做网络策略或调节已有socket选项，但没有遍历、重组native接收queue及维护`sk_rmem_alloc`的接口；调大buffer也不是实现该算法。pinned源码有collapse但无`tcp_collapse_max_bytes`；当前小值loopback基准没有高BDP条件，因此它是WAN方向备选，不借新延迟/消息大小为本轮追收益。

## eBPF反例：不作为候选或候选来源

- [BMC，NSDI2021](https://www.usenix.org/conference/nsdi21/presentation/ghigoff)：XDP/eBPF上的Memcached预栈缓存已经实现大幅应用收益；不能再以“内核KV缓存”这一名字主张普通eBPF做不到。
- [Electrode，NSDI2023](https://www.usenix.org/conference/nsdi23/presentation/zhou)：eBPF做分布式协议广播/确认等前置逻辑；用户协议offload本身不进入候选。
- [XRP，OSDI2022](https://www.usenix.org/conference/osdi22/presentation/zhong)：已有NVMe-driver eBPF hook的依赖读取/聚合，不再把这种存储offload当新候选。
- [DINT，NSDI2024](https://www.usenix.org/conference/nsdi24/presentation/zhou-yang)：eBPF事务常用路径；事务移入内核的应用收益不是差异本身。
- [Syrup，SOSP2021](https://stanford.edu/~kkaffes/papers/syrup.pdf)：eBPF/ghOSt做跨层调度；既是eBPF反例，也在此次明确排除的调度范围。
- [KFlex，SOSP2024](https://rs3lab.github.io/assets/papers/2024/dwivedi%3Akflex.pdf)：扩展eBPF的内存/执行能力；不能以“比普通eBPF更大的内核扩展”作为本次候选机制。
- [SOCKMAP/SOCKHASH](https://docs.kernel.org/bpf/map_sockmap.html)：已有socket parser、verdict、redirect和cork/apply-bytes。任何仅做这些事的“新TCP快路径”均应下调为反例；当前Redis组件是否有更强区别也必须按具体语义说明，不能只因换了入口就宣称eBPF不能实现。

## 查过但不投新测量的材料

- [FastCommit，ATC2024](https://www.usenix.org/system/files/atc24-shirwadkar.pdf)：受控单文件fsync458→162µs（约2.8×）；不是PostgreSQL TPS数字。完整性取舍也不能忽略：一组Varmail/NFS中较低平均延迟伴随约3倍更高p99。对应`ext4_sync_file`、`ext4_fc_commit`、数据flush、JBD2提交及恢复；eBPF/XRP的完成hook不能改变文件系统日志及重放格式。拟scope必须是PG专用inode/superblock及journal闭包，不是当前IRQ任务。pinned源码已经有FastCommit、FUA/flush实现；尚无确认过的论文实现差量，故不把开启现有选项算新机制，不安排实验。
- [epoll细粒度释放，2019补丁](https://lists.openwall.net/linux-kernel/2019/07/27/182)报告nginx220K→240K req/s（约9.1%，64核且每连接一请求）；[2023维护者讨论](https://lists.openwall.net/netdev/2023/03/08/101)解释refcount/销毁竞态。需要改`eventpoll_release_file`、`ep_remove`及ep对象寿命，普通BPF观察不能替代这些实现；但当前源码已有`eventpoll.refcount`/`ep_refcount_dec_and_test`，现有keepalive测试也不是该负载，不重复已有优化。
- [Userspace Bypass，OSDI2023](https://www.usenix.org/conference/osdi23/presentation/zhou-zhe)：非eBPF的DBT/SFI机制在KPTI开启的VM中给Redis GET4.4%–10.8%提升；但需要另一个动态翻译/运行时，不能在冻结工具链任务中悄悄引入，所以不是当前组件实施候选。
- [zIO，OSDI2022](https://www.usenix.org/conference/osdi22/presentation/stamler)：Linux上的透明copy消除主要在用户库，并依赖重映射/fault处理；不拿它的1.8×最大值冒充新的纯内核组件，fault策略也已被排除。
- [Rakaia，OSDI2026](https://www.usenix.org/conference/osdi26/technical-sessions)：核心为TCP RPC消息调度，属于本次排除范围；不把其5×相对KCM的throughput-under-SLO换称普通Redis吞吐。
- [ZeroNIC，OSDI2024](https://www.usenix.org/conference/osdi24/presentation/skiadopoulos)：Redis3.71×依赖FPGA NIC与软硬件数据路径，不能由当前VM内一个组件独立复现，不把硬件升级充作内核替换收益。
- ROS2的[官方跨进程共享内存比较](https://osrf.github.io/TSC-RMW-Reports/humble/sony-test-results/ROS-2_Fast-DDS_interprocess_performance-test-result.pdf)和[DDS调参说明](https://repo.test.ros2.org/en/rolling/How-To-Guides/DDS-tuning.html)说明现有用户态SHM/参数已经能解决部分问题；未找到同时有直接ROS2应用实测、非调度/fault、且确需不可由现有eBPF接口表达的具体内核补丁，不为了覆盖应用名单编造一项。

## 检索记录与下一决策

检索时间2026-11-27 UTC。查询覆盖USENIX/ACM作者论文与artifact、netdev/LKML原邮件、Linux官方BPF接口，以及本树源码；主要查询串为`Redis Linux zero-copy 2018 2026`、`SMC intra-OS shortcut loopback-ism`、`Coordinated Asynchronous Copy Redis`、`UKL syscall shortcut`、`tcp_collapse_max_bytes`、`epoll nginx epmutex refcount`、`fsync journaling PostgreSQL`和`ROS2 Linux zero-copy`。从宽泛zero-copy查询转为具体native所有权/接口改动；淘汰只有eBPF offload、已有开关、纯用户态库或硬件架构的结果。

核对的是来源自己的收益与代码语义，不是本机性能。Copier作者PDF正文网页抓取超时，但检索索引返回了§6.2.1/Fig.11的详细正文，已与其官方artifact对照；未取得的图内精确256B点不编造。此处函数落点凡标为“拟/推断”的均未声称是已验证patch hunk；协调者选中后再从对应完整artifact确定闭包。

建议协调者优先选1的完整native buffer/协议机制或2的内核copy子集；4作为1的后续小组件，不独立叠乘收益。3和5需先明确可由现有单组件覆盖的范围。不得据本文件直接改应用/基准/镜像、切新内核、增加helper/运行时或启动候选测量。已有Redis2097的结果只由其原五对实际数据和预写中位规则决定。

## Coordinator selection (2026-11-27 ~19:25 UTC)

- Selected first: candidate 3, the UKL-style syscall shortcut for the Redis process. The image already dispatches system calls through a per-task table (item 12 disassembly check, f66439a2ea), so a specialised read/write path for Redis's TCP sockets can be published to the Redis task or cgroup alone while every other process keeps the stock path; replacing the syscall dispatch itself is outside any eBPF hook. Source gain: Redis/memtier throughput +26%, p99 −22% (EuroSys 2023), of which the syscall shortcut is one part.
- Not possible on the frozen image: candidates 1 and 4 (SMC): the configuration has no CONFIG_SMC, so the subsystem is absent; kept as references.
- Candidate 2 (Copier kernel subset) next if 3 gives its number; 5 does not match the local workloads.

## Coordinator selection 2026-11-28 03:18Z: static HTTP receive path

The next selected application is nginx hot static GET, following the non-eBPF in-kernel HTTP lineage. Linux 2.5.30's [official changelog](https://www.kernel.org/pub/linux/kernel/v2.5/ChangeLog-2.5.30) records removal of kHTTPD. TUX must be distinguished: its author explicitly described it as [out of tree by choice in January 2005](https://lkml.iu.edu/0501.0/1738.html), rather than a second mainline removal. The author also [described TUX as a kernel networking testbed in 2001](https://lkml.iu.edu/0104.3/0814.html); this history is no prediction of our speedup. Implement only one existing-producer component and measure the retained nginx/wrk workload. Protocol scope and the prewritten five-pair median rule are in experiments/usecases/uc1-specialized/nginx-http-20261128/plan.md. Redis's exact fixed read-only scope is recorded in its scope.md.

## Copier follow-up for selection, 2026-11-28

Read-only source inspection only; no clone, second kernel tree, build, application edit or candidate measurement. The author PDF timed out again, so no new figure value is inferred. The [official artifact README](https://github.com/SJTU-IPADS/copier) specifies kernel-send for GET and a distinct modified Redis build; its Linux5.15.131 setup is an upstream reproduction recipe, not permission to replace our frozen base.

Concrete app boundary: the artifact's [GET build script](https://raw.githubusercontent.com/SJTU-IPADS/copier/artifact/redis/get-copier.sh) builds redis-6.2-copier-get with libc allocation, uses8clients, and starts at1024-byte values. Its [connection.c](https://raw.githubusercontent.com/SJTU-IPADS/copier/artifact/redis/redis-6.2-copier-get/src/connection.c) selects sendWithCopier instead of write under SEND_COPIER, which its [build header](https://raw.githubusercontent.com/SJTU-IPADS/copier/artifact/redis/redis-6.2-copier-get/src/BIND_CORE_CONFIG.h) enables. The [Copier API header](https://raw.githubusercontent.com/SJTU-IPADS/copier/artifact/redis/redis-6.2-copier-get/src/copier.h) maps that send wrapper to syscall606 and exposes mmap queue, worker creation/binding/deletion and copy-use synchronization APIs; receive uses syscall600 and completion descriptors. These are concrete interfaces beyond ordinary send/recv, not merely speculative TCP function names.

The inspected [kernel-send TCP implementation](https://raw.githubusercontent.com/SJTU-IPADS/copier/kernel-send/net/ipv4/tcp.c) still reaches skb_copy_to_page_nocache in tcp_sendmsg_locked; its [socket helper](https://raw.githubusercontent.com/SJTU-IPADS/copier/kernel-send/include/net/sock.h) still invokes copy_from_iter_full in the ordinary route. Therefore replacing the ordinary TCP body alone is not evidence that the artifact's asynchronous GET service has been ported. The custom service's exact kernel syscall/worker/queue/cancellation closure still needs to be traced before naming an executable subset. This is an inspection limit, not proof that every transparent kernel implementation is impossible.

Selection question: under unchanged Redis7.2.5/256-byte workload and frozen image, consider only a transparent kernel-copy subset that retains ordinary write buffer lifetime, fault/partial-copy results, ordering and completion semantics. It must identify how work is submitted/completed and how queued callbacks are drained before withdrawal, without requiring the application's custom syscall606 or its synchronization calls. The original modified-app/large-value gains do not establish a benefit for that subset. No new gain percentage is assigned, no source component is proposed as already runnable, and no measurement starts before coordinator selection. Current live-switch and simultaneous-scope observations remain the priority.

## Copier 发送闭包定位（2026-11-28，供协调选择）

本轮仅远端只读源码和本树文本核对，无第二份内核树、构建或测量。作者 kernel-send 固定为提交 `13fa2ee4a471c2541c459c897f6e16486c86d314`。GitHub 根递归树返回 truncated=true，随后分别读取 net/kernel/mm/lib/fs/arch 子树，六个子查询均未截断；不能拿根查询的缺项当实现不存在。

| 部分 | 固定版本来源与已确认入口 | 迁移含义 |
|---|---|---|
| ABI | [syscall表](https://github.com/SJTU-IPADS/copier/blob/13fa2ee4a471c2541c459c897f6e16486c86d314/arch/x86/entry/syscalls/syscall_64.tbl)：602创建、603删除、605绑定、606发送；另有全局队列与lazy变体 | 原应用的普通write没有自动进入这些专用入口 |
| 创建/停止 | [cp_thread.c](https://github.com/SJTU-IPADS/copier/blob/13fa2ee4a471c2541c459c897f6e16486c86d314/net/ipv4/cp_thread.c)：create_cp_thread创建上下文、保持调用者mm并启动worker，随后绑定；del_cp_thread设置停止、kthread_stop，再调用发送清理并释放上下文 | mm、线程与回调寿命在闭包内，不能只计发送函数 |
| 队列/worker | [cp_send_thread.c](https://github.com/SJTU-IPADS/copier/blob/13fa2ee4a471c2541c459c897f6e16486c86d314/net/ipv4/cp_send_thread.c)：send_prep_cp_thread分配约2MiB队列并返回anon-inode FD；queue_mmap映射队列；send_bind写文件queue_fd_in；thread_background_cp_in执行复制并更新完成状态 | 作者使用新文件字段与worker上下文；empty_release本身返回0，不能据关闭FD就声称worker已停止 |
| 发送/完成消费 | [cp_send.c](https://github.com/SJTU-IPADS/copier/blob/13fa2ee4a471c2541c459c897f6e16486c86d314/net/ipv4/cp_send.c)：sendto_copyer经专用inet/TCP路径进入tcp_sendmsg_locked_copyer；其迭代器复制把任务加入队列，仍有独立copyer发送/推送闭包 | 完成状态影响skb消费；存在cloned-skb分支在pskb_copy前等待descriptor。几个COPIER_WAIT宏调用是注释，不能写成每条发送路径均有同一等待 |

[内核定义](https://github.com/SJTU-IPADS/copier/blob/13fa2ee4a471c2541c459c897f6e16486c86d314/include/copyer/copyer.h)还包含4096项队列、skb关联的完成状态以及worker借用/放弃mm的约定。[IPv4构建清单](https://github.com/SJTU-IPADS/copier/blob/13fa2ee4a471c2541c459c897f6e16486c86d314/net/ipv4/Makefile)同时纳入发送、接收、同步、worker等多个单元，不能把目录里所有实验变体都称为Redis GET必要路径。本文只定位上述发送路径，未证明其全部异常/取消/重传情形。

冻结本树只读核对：syscall_64.tbl没有copyer/copier条目，去除注释后的include/linux/fs.h没有queue_fd_in标识符，include/linux/skbuff.h没有descriptor标识符。这里说的是作者字段/ABI不能原样引用，不是说现有组件系统不能用另一种存储或调用方式实现相应语义。没有为此增加检查、grant、helper或改镜像。

**供选择的内核子集目标（推断，尚无C组件）**：保持现有应用的普通write/send接口，在所选服务的内核发送闭包内部提交复制任务，与可独立的skb准备重叠，在依赖有效载荷的消费及系统调用返回前完成必要同步，保持用户缓冲区寿命、缺页/部分复制、信号和顺序语义。队列、worker、调用者mm、完成状态的存储以及撤回排空必须一起说明；不能把作者的新增对象字段当冻结对象里已经存在，也不能仅重命名tcp_sendmsg_locked就称复现Copier。该透明子集的同步位置和可重叠工作尚待设计，原256B/32连接负载下没有已知收益数字。它与作者修改应用、专用syscall及大值测试的完整方案分列，协调者可据此选择是否进入组件实现；本轮没有据此启动生产器、guest或计时。
