# Agent Workspaces：实测结果与范围

2208 唯一一组已完成：10轮、20臂交替，每项每boot 1000样本，20臂返回0、失败观察行0。1400条case行包含20条summary，另20个manifest；240000个原样本全部保留。十个eBPFOS臂各为trusted2/verified0、发布恢复2/2/errors0；OverlayFS没有组件发布，70条BPF计数明确N/A。

同一冻结Native、2GiB/4vCPU guest、host0–3、tmpfs，原harness/trace固定623fcce634。适配范围和用户态二进制哈希见plan.md及userspace-2206/2207。未重编内核/镜像，未补跑或剔除异常值。

## 延迟和生命周期速率

表中是每boot的原1000样本分位数，再取boot间中位数；不是pooled p99。分位数沿用原analyze.py的(n−1)×p线性插值。Native有20个reference boot，两种view各10个boot。单位µs。

| 操作 | Native lower reference p50 / p99 | eBPFOS p50 / p99 | namespace/OverlayFS p50 / p99 |
| --- | ---: | ---: | ---: |
| lifecycle | 4.940 / 212.801 | 5.475 / 85.141 | 7.975 / 242.171 |
| stat | 0.670 / 4.170 | 0.860 / 1.252 | 0.790 / 1.581 |
| open | 1.055 / 5.380 | 1.135 / 4.004 | 1.970 / 117.680 |
| access | 0.540 / 3.766 | 0.730 / 1.727 | 0.625 / 1.196 |
| readdir | 2.175 / 47.880 | 2.325 / 75.901 | 4.475 / 83.966 |
| exec | 1558.941 / 5437.736 | 1342.689 / 4122.566 | 1605.548 / 4301.756 |

| 生命周期whole-loop wall-rate | boot数 | 中位 次/秒 |
| --- | ---: | ---: |
| native | 20 | 34101.242 |
| ebpfos | 10 | 46164.739 |
| overlay | 10 | 25940.219 |

逐对生命周期p50差（eBPFOS−OverlayFS）中位-2.485µs，p99差中位-150.982µs。逐对Overlay/eBPFOS延迟比中位p50=1.450590、p99=2.663133；逐对eBPFOS/Overlay wall-rate比中位1.802574。逐对中位与表中中位数相除是不同统计量。

wall-rate使用1000除以完整lifecycle loop的wall秒数，包含前后条件oracle及每样本JSON日志开销；不是inner平均延迟的倒数。Native reference在进入view前访问physical base，路径/阶段及功能覆盖与view不同，不能当成功能等价view或据其快慢归因。

## 必须保留的限制

旧launcher漏掉CASE_REALTIME_START/END，20臂均未产生host-contention样本、end guest CPU counter及可恢复的load/runqueue区间。原contention.json保持0样本/null，不能解释成安静主机或零调度等待。两个既有观测marker仅为后续授权运行补齐（b17f858b48）；本组未重跑。这些数值描述本组实测，不排除主机竞争的影响，不作统计显著性声明。

OverlayFS通过原生whiteout替换upper/deleted.txt，组件只做策略mask；两者physical upper副作用不同。Overlay挂载仅覆盖logical ws，不宣称过滤raw backing aliases。冻结TMPFS_XATTR=n，实际mountinfo含uuid=null；未声称目录redirect/metacopy能力。七个BPF计数在Native baseline为N/A，不填成0执行或失败。

2196同进程线程展示仍失败：64个view观察为Native。冻结AUTOBIND/共享mm页表边界未改；2198最小独立进程oracle及2202完整组件matrix通过均不抹除此失败。普通/site2201/2205仍为lookup-13 pointer_provenance PC75（1失败230待定）、iterate-22 global_linkage PC39（1失败77待定），日志未截断；实际执行明确trusted，报告不gate发布，不称verified-safe。

FUSE_FS=n，guest无FUSE。FUSE条件、完整四条件比较及真实五对build/FUSE均未执行；不能混入host FUSE或旧namei_ext的5.51/62.64µs数字。原先写下的五对任务时间中位规则没有被latency或wall-rate替代，当前不发出该KEEP判定。

## 交付

cohort-2208保留20个完整raw压缩包及SHA256、source-result.json、arms.json、per-boot.csv、pairs.csv、summary.csv/JSON、原命令与报告作业2209。RSS采样峰421650432B、PSS采样峰381847552B（4个进程使用RSS fallback），12GiB参考预算未超，既有owner journal当前live成员0；不当成完整程序内存/生命周期证明。

可用条件的这一次cohort已结束，不重复运行。完整FUSE/真实build比较仍受冻结配置约束；继续后续独立任务时保留这个未完成项。

## 07:02Z real-task continuation

Coordinator explicitly authorizes replacing FUSE with the available namespace/OverlayFS workspace for the real five-pair task; the FUSE gap no longer blocks that run. The rule is recorded first in build-plan.md (340d3d9433): median(eBPFOS−Overlay build wall_ns)<0 with existing successful build/ELF, workspace/lower integrity and publication/restoration. Each pair uses one guest and the identical agent-build cgroup for both arms, original standalone compilation.guest_build command, read-only existing workload disk, fresh branch outputs and fixed alternating order. No new build disk or duplicate Linux/services cohort. The existing CASE marker observer is active, with original raw host samples bracketed per arm and independent guest counters. Preparation yielded five scripts/metadata without a guest; this is not a measured result. W3 code is retained uncompiled until this real task ends.

## Real-task five-pair result (2211)

The authorized namespace/OverlayFS substitution completed the one original five-pair cohort: ten libbpf builds and existing ELF validations returned0, twenty inside-view observations passed, common lower fingerprints stayed unchanged, and each eBPFOS arm loaded trusted2/verified0 and published/restored2/2/errors0. Both arms in every pair ran in one guest and exactly 0::/agent-build. All workers and holders ended normally, bind mounts and owned path references were released, and build cgroups were empty.

Paired build-time differences (eBPFOS−Overlay) are +10.003348127, −10.346316036, +10.579012439, −6.068234969, +5.768835522 seconds. The median is +5.768835522 seconds: WITHDRAW under the rule written first. Two of five eBPFOS labels are faster; this count is descriptive and is not an added acceptance gate. Every pair's first arm is slower than its second, irrespective of view label. Preserve that order association and the full raw timings; this does not isolate a causal view cost, and neither order effects nor contention justify a repeat.

The existing observer is now active: every arm has boundary-bracketed host samples (7–18), load1 maxima3.71–5.71 and separate vCPU runqueue spans, plus its guest CPU counters. Those spans include recorded console-boundary padding/ELF validation and are not claimed to be the exact make-only interval. Primary timing is unchanged compilation.guest_build wall_ns. W2's real-task step is now completed with a negative keep decision; FUSE remains absent but no longer blocks this authorized substitute. Proceed to the selected W3 preparation without changing the frozen image or rerunning2208/2211.

### Final real-task artifacts

| Pair | First | eBPFOS s | Overlay s | Difference s |
| --- | --- | ---: | ---: | ---: |
| 0 | ebpfos | 16.066509929 | 6.063161802 | +10.003348127 |
| 1 | overlay | 6.513915198 | 16.860231234 | -10.346316036 |
| 2 | ebpfos | 17.488897437 | 6.909884998 | +10.579012439 |
| 3 | overlay | 8.193462190 | 14.261697159 | -6.068234969 |
| 4 | ebpfos | 14.276198098 | 8.507362576 | +5.768835522 |

build-2211 contains all five complete raw pair archives (ten ELF products), SHA manifests, arms.csv/pairs.csv/source-result.json and the final summary. All ten ELF SHA256 values equal 3360723dfed17dd039bc0df2a2655db88b9d13449c4ab4efb015caec86909228. All source-input fingerprints equal 2bb91d5b7373ed0cd00d3a03be0fb6c595a00e1896f02da68f13356e8453b738. This equivalence is reported separately from the original ELF validation; it adds no new acceptance gate.

2212 is posthoc reporting only. The parent2211 resource sample records RSS747499520B/PSS714967040B with five RSS fallback processes, budget12GiB not exceeded, recorded owned live members0. Host per-arm sample bounds and guest counters remain in the raw/CSV. WITHDRAW is the recorded decision; it did not revert source or change the frozen image.
