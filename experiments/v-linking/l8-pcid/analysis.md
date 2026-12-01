# L8b: PCID capability check and PTI/read controls

## Question

Can PCID and INVPCID keep translations across L8 kernel-view changes, with
PTI on and off, and how does the whole shared-overlay read path compare with
Native? **This host cannot answer the tagged-switch question.** KVM rejects
PCID/INVPCID exposure. The completed controls below use real KVM with PCID
absent; they must not be read as no-flush switch measurements.

[Configuration](config.json), [capability CSV](capability.csv),
[measurement CSV](results.csv), [reproduction notes](../../../runtime/link/ptview.md).
The design documents are unchanged.

## Setup

The node is an AMD EPYC 7R12, family 17h, with 48-bit virtual addresses. The
following requests were actually tried with KVM, rather than inferred from a
QEMU CPU model name:

| Request | Result |
|---|---|
| `host,+pcid,+invpcid,enforce` | KVM rejects both features; QEMU exits 1. |
| `EPYC,+pcid,+invpcid,enforce` | KVM rejects both features; QEMU exits 1. |
| `host,+pcid,+invpcid` | Guest boots after filtering both features out. |
| `host,+la57,enforce` | KVM rejects LA57; QEMU exits 1. |

Raw requests, stderr, host CPU information and the filtered guest's CPU flags
are under `results/ptview-l8-pcid/capability/`. Final measurements use `-cpu
host`. Every measured guest reports PCID=0, INVPCID=0, CR4.PCIDE=0 and LA57=0.
The same kernel image boots with `pti=off mitigations=off` and `pti=on
mitigations=off`; a kernel ioctl confirms the active PTI mode in each boot.
Five-level testing is skipped because the host does not support it.

The image has four vCPUs and 2 GiB RAM. It is the retained L6 source snapshot
plus the L8 overlays and the small L8b PTI change. Concurrent kernel work from
other workstreams is excluded. Clang/LLVM/LLD 18.1.3 build Native code with LTO off;
kernel BTF uses pahole 1.25, and the module uses the retained pahole 1.31 with
L6's variable/global-variable flags. Only the L6 selection rule is verified
eBPF. The ext4 wrapper and direct-call test body remain Native staged code.

L8b allows PTI in the optional prototype configuration and removes its cold
PTI refusal. It retains the PCID refusal: enabling a tagged view on another
host still requires implementation and validation. The task's kernel half
continues to map the copied table and function-entry pages at their original
addresses. PTI's user page tables stay separate. With PTI active, an unchanged
neighbour is checked against its original global-bit state, rather than
assuming Linux initially marked it global.

The microbenchmark repeats L8's four arms. Each of 24 trials executes 10,000
pairs: two calls and two loads of the real ext4 operations-table field. The
change-and-return arm performs two actual CR3 writes through Linux's
non-PCID temporary-mm path. The L6 arm performs two real cached-owner handoffs;
the same-view arm requests its current view and skips the architecture switch.
Native runs in a separate boot with `native_only=1`, which skips page-copy
preparation and its persistent page splits. This Native baseline uses the same
prototype-enabled image, rather than a separate unmodified upstream build.
Timing excludes rule execution,
allocation, binding and PMU setup. Serialized boundary, instruction-entry and
table-load probes retain the original measurement overhead.

The whole-operation control uses two lightweight containers, with separate
mount/UTS namespaces, cgroups, overlay mounts and upper/work directories. They
share one ext4 lower file and the same two nonzero page-cache physical page numbers, verified
through their overlay mappings. They are pinned to guest CPUs 0 and 1. One
boot has no views; a separate boot binds container 1 to the selected view and
leaves container 0 global. Each child warms the path, then runs 12 synchronized
trials of 10,000 iterations. An iteration resets the offset with `lseek`,
reads all 8192 bytes through `read(2)`, compares every byte and accumulates a
sampled checksum. The input has byte i equal to `'a' + i % 23`. Both children
check output and rollback; the selected wrapper must count exactly 10,000
reads per timed trial. That diagnostic counter is part of the selected whole
read cost. This is a warm read/seek/compare measurement, not bare read latency
or storage throughput. Wall time uses `CLOCK_MONOTONIC`; CPU time uses
`getrusage`.

Reusable inputs occupy about 7 MiB in `/workspaces/ptview-pcid-inputs`: image,
config, module and static controller. The existing lower image is reused by
symlink. There is no second vmlinux or source copy; the existing
`/var/tmp/ptview-l8` source/build/module tree is reused.

## Results

Final cohorts are `kvm-off-9` through `kvm-off-11` and `kvm-on-9` through
`kvm-on-11`, under `results/ptview-l8-pcid/`. Each cohort passes all four KVM
guest modes: Native micro, view micro, Native reads and view reads. All
output, shared-page, inherited work/IRQ/softirq and rollback assertions pass.
Values below are medians of three boot medians; ranges cover those three
boot medians, not confidence intervals. Earlier attempts are retained in the
CSV but excluded from these tables.

All measurements below have **PCID disabled**.

| PTI | Micro arm | ns/pair (range) | TSC ticks/pair | dTLB misses/pair | iTLB misses/pair |
|---|---|---:|---:|---:|---:|
| off | Native, separate boot | 6.72 (6.64–7.48) | 14.76 | 0.0268 | 0.0342 |
| off | Request current view | 12.08 (12.04–12.30) | 26.56 | 0.0280 | 0.0342 |
| off | View change and return | 1201.00 (805.29–1655.54) | 2642.09 | 2.1724 | 2.1932 |
| off | L6 owner handoff | 48.87 (46.07–49.39) | 107.49 | 0.0425 | 0.0487 |
| on | Native, separate boot | 6.75 (6.51–6.91) | 14.83 | 0.0272 | 0.0341 |
| on | Request current view | 12.11 (11.55–12.27) | 26.62 | 0.0284 | 0.0347 |
| on | View change and return | 1572.05 (1112.53–4904.37) | 3458.40 | 28.3422 | 10.3675 |
| on | L6 owner handoff | 48.60 (48.52–48.96) | 106.90 | 0.0442 | 0.0469 |

The paired view changes remain more costly than the L6 handoff in these
untagged controls. PTI changes the translation path and increases the measured
miss counts. Host interference prevents treating the elapsed-time difference
as an isolated hardware cost or comparing it directly with the older L8 run.
The Native peer inside each view boot is also retained in the CSV.

Serialized probes include their own timestamp and access overhead:

| PTI | Arm | Boundary request, TSC ticks | Following instruction entry | Following table load |
|---|---|---:|---:|---:|
| off | Native | 48.83 | 50.30 | 48.33 |
| off | Current view | 49.90 | 50.35 | 48.67 |
| off | View change | 202.39 | 93.08 | 93.61 |
| off | L6 handoff | 96.43 | 50.42 | 48.48 |
| on | Native | 48.84 | 50.31 | 48.30 |
| on | Current view | 50.07 | 50.25 | 48.29 |
| on | View change | 718.30 | 50.14 | 169.61 |
| on | L6 handoff | 96.08 | 50.26 | 48.31 |

Whole warm read/seek/compare iteration, in microseconds:

| PTI | Boot | Container | Wall µs/iteration (range) | CPU µs/iteration |
|---|---|---|---:|---:|
| off | No views | 0 | 1.44 (1.42–2.47) | 1.44 |
| off | No views | 1 | 1.72 (1.65–2.33) | 1.72 |
| off | Views, global peer | 0 | 1.92 (1.63–3.42) | 1.92 |
| off | Views, selected | 1 | 1.58 (1.55–3.92) | 1.58 |
| on | No views | 0 | 9.01 (6.57–12.67) | 9.01 |
| on | No views | 1 | 9.89 (6.87–11.38) | 9.89 |
| on | Views, global peer | 0 | 7.70 (7.61–7.71) | 7.70 |
| on | Views, selected | 1 | 7.29 (7.28–7.52) | 7.29 |

The wide ranges and separate boot scheduling do not support a reliable
percentage overhead or speedup for views. Both view-boot containers execute
the existing read path in their stable mappings; this workload does not force
a view change per read. With PCID absent, PTI also adds its normal user/kernel
translation changes around each syscall. The selected wrapper counter and
changed global-page state further limit attribution solely to view mappings.

## Limits

PCID, INVPCID and five-level paging are unavailable on this node. CPU model
flags cannot create those KVM capabilities. No result here shows retained
PCID translations, INVPCID operation or a no-flush CR3 switch. A capable host
and a tested tagged-view implementation are still needed.

These are scoped Native prototype controls, not whole-image admission or a
formal proof. L8's explicit owner boundary, one task using each mm, drained retained
work, fixed mappings/text and code-lifetime restrictions remain. Shared-mm
conflicting choices, automatic task/object adoption and dynamic mapping
publication are unfinished. NMI and FRED were not separately exercised.
Rollback restores the original mappings and dispatch; page splits and global
bit changes from preparation remain for that boot. The separate Native boots
avoid charging that persistent preparation to the baseline.

This shared node runs other workstreams concurrently. Guest pinning is not host CPU
isolation. Scheduling, PMU virtualization and cache interference limit causal
claims about small differences. TSC ticks are constant-rate timestamp ticks,
not actual core cycles. Generic TLB counters use the family-17h events
`0xf045` (data read L2 misses/page walks) and `0xff85` (instruction misses in
both levels). They include surrounding counter-control work; serialized
probes also include timestamp fences and control flow. They do not isolate a
bare CR3 instruction or a per-access miss penalty.

The CSV retains earlier attempts and failed modes. The first whole-read
attempt (`kvm-off-1`) stopped because the minimal image has
`CONFIG_POSIX_TIMERS=n` and rejects `CLOCK_PROCESS_CPUTIME_ID` with EINVAL.
The same image supports the replacement monotonic/getrusage measurements;
the clock probe records both outcomes. Regular view modes in `kvm-off-2`,
`kvm-off-5` and `kvm-off-6` stalled and are excluded from final timings. Review
found and removed a fixture worker-reference race. A later QMP register
capture still showed its preemption-disabled borrower spinning while peers
were idle; it did not establish the blocked task's stack or exact wait cycle.
The final controller additionally completes cold borrower setup in both
children before either enters PMU setup under the shared owner mutex. These
fixture repairs occur outside timing. Earlier incomplete evidence remains in
`results/ptview-l8-pcid/`, including `diagnostic-3476635.json`.

Kernel change `f49e4002861a` was pushed to the kernel repository before
the parent gitlink. `make test LIT_JOBS=4` exits zero: 1,739 host tests pass,
20 skip, and 135 guest cases are deselected; 359 compiler cases pass and
198 are unsupported. The full log is
`results/ptview-l8-pcid/make-test-retry.log`. An initial full run failed six
assertions in other-workstream test files being changed during that run; those
failures remain in the initial log. A focused retry passes 27 tests before
the fresh full run above. The separate final KVM cohorts pass all 24 guest
tests. These results provide scoped execution and regression evidence, not
a whole-image proof.

## Conclusion

The requested PCID retest is blocked by host capability and remains unmeasured.
The PTI-on/off and shared-overlay read controls provide a separate, explicitly
untagged result. They cannot establish whether PCID closes the L8 switch-cost
gap against L6 or Native.
