# Safe WRMSR value widths under the INTEL-advertised KVM profile

Recorded from `results/px3-wrmsr-width-vendor-intel-20261010-01/`. GCC 13.3.0/GNU ld 2.42 builds against frozen `b809cfaaf37b`; QEMU 8.2.2 runs four-vCPU native KVM on Linux 7.1.8-00269-gb809cfaaf37b-dirty #63 SMP PREEMPT_DYNAMIC. Host Linux is 6.8.0-124-generic on AMD EPYC 7R12. QEMU uses `host,vendor=GenuineIntel`; both guest model strings remain AMD. A CPU-1 worker and pinned hard timer exercise clean/dirty parent-register halves and low/full MSR values with unchanged Linux safe-WRMSR recovery.

The IRQ-disabled window installs a baseline, attempts WRMSR from EDX:EAX, captures full RAX/RDX/flags and reads resulting state before restoring actual TSC_AUX. Separate RDMSR observations check restoration; GS is untouched and timers/workers join. The [calls, state, notices and verdicts](px3-wrmsr-width-vendor-intel-20261010-01.cases.csv) show dirty parent-register upper halves changing no paired result because they lie outside EDX:EAX. Nonzero upper MSR-value bits trigger safe -EIO recovery under the Intel-advertised profile and leave the installed baseline unchanged. This is advertised guest-vendor behavior on the same AMD host, not physical Intel execution. Unsupported guest PMU/intel_pstate model notices remain literal initialization diagnostics. Original/restored MSRs, full input parents, flags and contexts match. Fault vector/error code are untraced; safe status records the registered recovery.

The [grouped audit](px3-wrmsr-width-vendor-intel-20261010-01.grouped-audit.csv) retains native timing distributions and the watchdog notice. Those windows include baseline installation, write/recovery, reads, snapshots, restoration and clocks; virtualization/outlier causes are untraced. They are no isolated WRMSR price or native/BPF comparison.

Current assessment: the [producer report](../../../experiments/proto/archive/native-abi/wrmsr-width-vendor/README.md) and [register/value-width lesson](../../lessons/wrmsr-parent-bits-and-msr-bits-have-different-contracts.md) support preserving the full source MSR value and configured CPU/fixup contract. Narrowing the value before WRMSR would erase the observed cross-profile failure. There is no BPF admission, general physical-CPU claim, memory-ordering/migration/NMI guarantee, product rule or WK gain.

Storage, date and raw status are in the [index](INDEX.md). Young raw remains retained. No compiler or guest ran for this data review.

Reader inspection version: 11. Table format revision: 2. Key-data format revision: 2.
