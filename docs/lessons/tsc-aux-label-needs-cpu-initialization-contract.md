# RDPID and RDTSCP labels need the OS CPU initialization contract

The [native TSC_AUX prototype](../../experiments/proto/tsc-aux-cpu-labels/README.md)
executed 256 calls on four KVM vCPUs, including 128 hard-timer calls. Its
analysis cites `results/px3-tsc-aux-cpu-labels-20261010-01/`; the adjacent
[260-row CSV](../../experiments/proto/tsc-aux-cpu-labels/measurements.csv)
retains full results, original/restored values, contexts and timings.

The original TSC_AUX labels were 0–3, matching the respective Linux CPU
numbers. Temporarily installing zero, one, `0x12345678` or `0xffffffff`
changed both RDPID and RDTSCP's AUX result to that label on every CPU.
The CPU itself stayed unchanged. Of 256 results, 224 differed from the
actual CPU and 128 were outside the four-CPU range. All unsigned results
had zero upper register halves; every original MSR value was restored
inside the assembly window before C resumed. Full flags and context
checks passed. This was native AMD/KVM execution, with no BPF admission
or NMI, migration, hotplug or timestamp-ordering test.

[Intel's system manual, section 19.17.2](https://cdrdv2-public.intel.com/858456/253669-088-sdm-vol-3b.pdf#page=189)
assigns the AUX field to privileged software initialization. Frozen Linux
`b809cfaaf37b:arch/x86/kernel/cpu/common.c:setup_getcpu()`, retained in the
raw archive, writes `(node << 12) | cpu`. Its `asm/segment.h` readers decode
that encoding. The matching node-zero labels in a booted guest are therefore
an OS convention established before these reads, not an inherent array
bound of the hardware instruction.

For compilation, preserve this result as a scalar and preserve the source
MSR initialization and decoding. Using it as a CPU index depends on that
initialization on each CPU and the source's range handling; converting it
to a this-CPU pointer also needs the existing memory and context rules in
[design.md](../design.md). A lowerer cannot infer a bounded CPU index merely
from the RDPID/RDTSCP opcode. This observation adds no verifier rule and does
not establish that stock BPF admits any proposed CPU-base operation.
