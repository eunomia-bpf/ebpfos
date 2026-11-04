# RDPID and RDTSCP labels need the OS CPU initialization contract

An instruction returning a CPU label does not inherently return a bounded
CPU-array index. Its meaning depends on software initialization and decoding.

## What happened

On 2026-10-10 [30b284e9b](https://github.com/eunomia-bpf/ebpfos/commit/30b284e9be9e9a5003a6a5edd30f737d951836a0)
published the native controls below. The [producer](../../experiments/proto/archive/native-abi/tsc-aux-cpu-labels/README.md)
retains GCC 13.3.0, GNU ld 2.42, QEMU 8.2.2 and native Linux build #63.

The [native TSC_AUX prototype](../../experiments/proto/archive/native-abi/tsc-aux-cpu-labels/README.md)
executed 256 calls on four KVM vCPUs, including 128 hard-timer calls. Its
analysis cites `results/px3-tsc-aux-cpu-labels-20261010-01/`; the adjacent
[260-row CSV](../../experiments/proto/archive/native-abi/tsc-aux-cpu-labels/measurements.csv)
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
[design.md](../../docs/design.md). A lowerer cannot infer a bounded CPU index merely
from the RDPID/RDTSCP opcode. This observation adds no verifier rule and does
not establish that stock BPF admits any proposed CPU-base operation.

## Root cause

RDPID and RDTSCP read a privileged-software-programmed TSC_AUX field. Linux's
CPU/node encoding supplies the meaning of a label that initially resembles
a CPU number. The [non-CPU-label controls and frozen setup source](../../experiments/proto/archive/native-abi/tsc-aux-cpu-labels/README.md)
demonstrate that changing the label changes no actual CPU. Neither zero upper
register bits nor a node-zero boot value supplies a pointer/bounds proof.

## Options and trade-offs

The inferred compiler choices are opcode-only scalar lowering, source-backed
CPU/node decoding, or treating the raw label as an already bounded index.
Scalar lowering preserves the read but still needs the surrounding Linux
initialization/decoding before a this-CPU access. Treating the label as bounded
is simpler and fails the out-of-range controls. Preserving source initialization
on every CPU costs bootstrap/context analysis; hotplug and migration remain
untested here. Invented clamping can change source behavior. Stock typed access
still needs range and pointer authority. [Design P1/P3/P4/P7/P8](../../docs/design.md)
requires both instruction semantics and the OS contract, with no extra budget.
Instrumented read/write windows select no efficient compiled implementation
or isolated instruction cost.

## Decision and rule location

[Design Compilation and Bootstrap](../../docs/design.md) owns instruction and CPU-state
semantics. The [probe](../../experiments/proto/archive/native-abi/tsc-aux-cpu-labels/probe.c) restores
actual MSR state before C resumes and keeps Linux's separate CPU observation.
This is a bounded native oracle, not a proposed product CPU-pointer primitive.

## Notice it early

Change labels independently of the actual CPU; include maximal unsigned labels
and inspect full destination halves and restoration. Record initialization and
decoding source, all CPU/context checks and absent migration/hotplug/NMI tests.
[Complete measurements](../../experiments/proto/archive/native-abi/tsc-aux-cpu-labels/measurements.csv).

## Related lessons

[Per-CPU instance arrays and section bases](percpu-instance-arrays.md),
[FS-base scalars and pointer authority](fsbase-width-and-canonicality-do-not-grant-pointer-authority.md),
[WRMSR value widths](wrmsr-parent-bits-and-msr-bits-have-different-contracts.md).

The [October18 real-global comparison/CSVs](../../experiments/u-imports/global-spans-20261018/analysis.md) catches a separate CPU-observation trap in its native oracle:Clang reuses a nonvolatile CPUID intrinsic after affinity changes. The first KVM pair returns zero for every native CPU label while the compiled kernel table supplies distinct APIC IDs. Explicit volatile observations preserve each post-affinity read;all2,048 final records match. A labeled source reconstruction has two CPUID instructions (capability plus one value);the corrected client has four fresh values. Affinity calls alone do not force a compiler to reevaluate a pure instruction intrinsic. This is oracle/compiler evidence,not a new CPU-bound or pointer capability.
