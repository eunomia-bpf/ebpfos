# Mechanism comparison under the frozen evaluation

## Question and setup

Todo25 answers RQ2 and RQ7: which mechanisms change kernel behavior, what
scope they expose, and what transition measurements actually establish.
This is the image-independent part of the existing USECASE list, undertaken
while will's final isolation inputs are being restored. It starts no guest,
producer, compiler or new benchmark and changes no paper or design file.
Image CC/LD/AR are0/0/0; new queue jobs and new guest runs are0.

The comparison uses cached source at kernel c6426300d8, the retained
namei_ext parent tree623fcce634, existing experiment CSVs and primary
documentation. The local source checkout has another workstream's modified
gitlink; source observations below explicitly use the cached frozen commit,
without checking out or creating another source tree. The existing will
kernel.config is recorded separately as a pre-restore observation. Its
contents do not establish the identity of a boot that has not run.

## Capability and granularity

The full rows, prerequisites, retirement behavior, missing measurements and
source locations are in [comparison.csv](comparison.csv).

| Mechanism | Unit changed and scope | Kernel prerequisite | Transition evidence here |
|---|---|---|---|
| Linux livepatch | Native functions; tasks converge to the patch state | Livepatch, dynamic ftrace and modules | Documentation; no matching timed run |
| kpatch | Builds/manages native livepatch modules | Compatible enabled base and patch build inputs | Documentation; no prepared patch-module cohort |
| sched_ext | Scheduler policy; partial mode selects SCHED_EXT tasks | Existing sched_ext/BPF/BTF interface | Two historical guests, six cycles each |
| struct_ops | Registered operation callbacks; subsystem-specific instances | An existing registration and verifier interface | Frozen source registers TCP and qdisc types; timing unmeasured |
| namei_ext | Lookup/readdir actions selected by cgroup and path context | Added namei_ext kernel hooks/API | Retained policies and attachment source; timing unmeasured |
| Namespaces/container | Resource and application views sharing a kernel | Existing namespace controls | Case5 runtime comparison remains separate |
| KVM VM | Whole guest execution context, per VM | Host virtualization plus guest image | Case5 runtime comparison remains separate |
| eBPFOS component experiment | Prepared program graphs/operation maps; global and cgroup compositions | Existing modified base and component producer | Retained prepared-policy updates; retirement regression pending |

Livepatch's consistency transition is per task, using stack and kernel-exit
conditions to converge to one patch state. This is different from an API
for maintaining arbitrary tenant-selected kernel versions. Patch authors
also handle state changes that affect rollback. These are documented
mechanisms, not new measured guarantees.
([Livepatch](https://docs.kernel.org/livepatch/livepatch.html),
[system state](https://docs.kernel.org/livepatch/system-state.html).)

kpatch packages native function changes for that infrastructure and exposes
patch callbacks. Its module-generation requirements and state-handling
work remain relevant when comparing a component producer with a patch
toolchain. No kpatch patch module is built here.
([kpatch](https://github.com/dynup/kpatch),
[author guide](https://github.com/dynup/kpatch/blob/master/doc/patch-author-guide.md).)

sched_ext already exposes scheduler policy callbacks and can leave fair-class
tasks outside a partial scheduler. Generic struct_ops likewise supports
kernel-registered interfaces, rather than arbitrary internal functions.
The frozen source's net/ipv4/bpf_tcp_ca.c and net/sched/bpf_qdisc.c register
tcp_congestion_ops and Qdisc_ops respectively. Therefore the comparison
does not describe stock BPF as limited to one global TCP policy, or use an
existing sched_ext capability as evidence for a new extension boundary.
([sched_ext](https://docs.kernel.org/scheduler/sched-ext.html),
[BPF syscall API](https://docs.kernel.org/7.1/userspace-api/ebpf/syscall.html).)

The retained namei_ext policy selects registered targets for names such as
portal through a custom context. Its benchmark calls bpf_prog_attach with
BPF_CGROUP_NAMEI_EXT. These are concrete examples of a supplied hook API,
not arbitrary function replacement. The custom names are absent from the
frozen c642 UAPI/namei/readdir sources inspected here.
([policy](https://github.com/yunwei356/ebpfos-dev/blob/623fcce634/bpf/policies/select_portal.bpf.c),
[context](https://github.com/yunwei356/ebpfos-dev/blob/623fcce634/bpf/include/namei_ext.h),
[benchmark](https://github.com/yunwei356/ebpfos-dev/blob/623fcce634/bench/workloads/namei_ext_bench.c).)

Namespaces expose resource views and membership operations such as setns;
they do not alone select arbitrary function versions in the shared kernel.
A VM exposes a separate guest execution/memory context. Guest boot or
migration and namespace entry have different endpoints from publication
of a prepared function graph. Neither is assigned a zero switch cost.
([namespaces](https://man7.org/linux/man-pages/man7/namespaces.7.html),
[KVM API](https://docs.kernel.org/virt/kvm/api.html).)

## Retained timing results and their endpoints

[retained-sched-ext.csv](retained-sched-ext.csv) carries all eight original
summary rows, including the signal syscall, with the source filename.
The following values are copied from that summary; no new statistic or
merged cohort is introduced.

| Historical observation | Copy1 median ms | Copy2 median ms | Endpoint |
|---|---:|---:|---|
| sched_ext attach |75.9354655|73.6069185|Before fork to observed enabled; includes loader, verification and JIT |
| sched_ext detach |50.0091865|38.032566|Before SIGTERM to observed disabled |
| Loader exit |50.026877|38.0502665|Before SIGTERM to observed process exit |

The original protocol uses CLOCK_MONOTONIC and a1ms sysfs polling interval;
scheduling and observation delay remain in these intervals. The two copies
are separate. Their comparison image predates the frozen c642 cohort.
See the [original analysis](../sched-ext-switch-20261026/analysis.md).

For context, the retained virtio-net component experiment reports prepared
policy-update syscall median/max of0.032686/0.036433ms on Native and
0.036842/0.038954ms on AOT. Graphs were already loaded. These values are
neither cold attachment times nor all-CPU pause measurements. Dividing the
sched_ext attachment values by them would not establish a switch speedup.
See the [existing within-boot analysis](../../final-real-applications/component-within-boot-20261123/analysis.md).

## Freeze constraints, missing records and conclusion

The retained will config has FUNCTION_TRACER disabled, no enabled LIVEPATCH
or dynamic-ftrace option, and SCHED_CLASS_EXT disabled. HAVE_LIVEPATCH alone
does not enable livepatch. Cached frozen kernel/livepatch/Kconfig confirms
the dynamic-ftrace dependency. The restored config and runtime interfaces
must still be read before making a new availability claim. No feature is
enabled and no base is rebuilt for this comparison. The historical
namei_ext kernel object621aff8d1b is unavailable; its hook implementation
and old runtime cannot be reconstructed from the retained policy alone.

For struct_ops, the exact prepared policy object, its applicable registration
and a matching load/unregister observation window are missing. Container/VM
application and isolation measurements belong to the existing case5 arms;
their guest outputs and matched workload/protocol are still needed. Host
/dev/kvm availability concerns the host, not nested KVM support in the guest.
No unrelated startup benchmark is substituted for a publication interval.

The eBPFOS row is also bounded by actual evidence. Native2472 exposed a
stored callback outliving released code. The whole-version FD holder and
post-loader callback witness await their guest regression and memory
observations. Historical ext4 loads used trusted programs; item24 will
record normal-verifier shares and actual execution tiers. These open
results remain open in the comparison.
([retirement analysis](../../obligations/loader-side/callback-release-20261124/analysis.md),
[item24](../../verifier/upstream-packages-20261124/analysis.md).)

The capability/source table and retained timing transcription are complete.
Todo25's feasible runtime additions remain pending the restored inputs and
the higher-priority retirement/item24 runs, alongside the specified case5
protocol. The table supports a comparison of extension boundaries and scope;
it supplies no uniform latency ranking or new isolation result.
