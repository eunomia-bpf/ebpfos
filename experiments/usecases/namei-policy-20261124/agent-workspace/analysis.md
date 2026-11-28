# Agent Workspaces：当前实测边界

问题是已有组件能否在自己的作用域中提供分支路径、隐藏及目录项过滤，并执行未发布 namei_ext 的原 AgentFS-derived trace。使用同一冻结 Native、2GiB/4vCPU guest、host0–3、tmpfs；不编译镜像或内核。原始代码/trace固定623fcce634，适配范围与哈希见plan.md和各userspace归档。

| 作业 | 实际结果 | 边界 |
| --- | --- | --- |
| 2196，r2同进程线程 | 64个view观察均Native；capture2/stock64/release1通过 | 共享mm的AUTOBIND视图不能据此声称线程隔离 |
| 2198，r2独立进程 | 131行全部通过；trusted2，发布恢复2/2/errors0 | 最小功能oracle，非完整trace或性能 |
| 2199/2200，r3与原C harness | 两入口producer0、用户态编译0 | 父目录作用域/7原计数接口，未改checker/image |
| 2202，r3原完整matrix | 70 case行（含summary）、520样本、1 manifest，失败0；trusted2/verified0、发布恢复2/2/errors0 | 包含outside、权限、symlink、create/rename/unlink、负缓存及lower保留；描述性样本非完整RQ2 cohort |
| 2204，Native namespace/OverlayFS | 相同70 case/520样本/manifest，失败0；7个BPF计数N/A | 原生whiteout修改upper；mountinfo留存，未声称目录redirect/metacopy可用 |
| 2201/2205，r3普通/site | lookup-13 pointer_provenance PC75/1失败230待定；iterate-22 global_linkage PC39/1失败77待定，未截断 | report-only；实际执行明确trusted，无verified-safe声明 |

当前支持不同进程作用域中的完整trace，不支持已失败的同进程两线程展示。FUSE_FS=n，guest无FUSE；不能伪造FUSE或真实build/FUSE对照。原5.51us/62.64us为参考，不是eBPFOS数字。下一步仅运行已写协议的一次可用条件RQ2 cohort；所有新性能结论尚待实际数据。

可用条件的唯一RQ2 cohort作业2208/trial1795848230230121400已启动（2026-11-28T06:43:50.971Z）。20个臂/10轮交替，每项1000样本；每boot保留Native lower参考及独立whole-loop wall-rate。初始三个臂返回0、各12091行，每个12种metric各1000样本；这不是整组结论。原始输出/workspaces/store/trees/edit-loop-native/raw/agent-workspace-rq2-cohort-20261128，完整命令见cohort-2208。全部结束后统一汇总，不补跑以改善中位数；FUSE及五对build/FUSE仍未执行。
