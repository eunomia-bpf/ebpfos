# Safe WRMSR register widths and guest-vendor semantics

Question: are unused upper register bits and upper MSR-value bits equivalent
when writing TSC_AUX, and does the advertised guest CPU vendor affect failure?

Setup: two sequential four-vCPU KVM guests on the same AMD host, using the
same native probe source. QEMU CPU settings are `host` and
`host,vendor=GenuineIntel`; both guest model strings still say AMD EPYC 7R12.
A worker bound to CPU 1 makes 128 calls per guest: two register modes × four
64-bit values × eight trials × task/hard-timer context. There are 64 pinned
hard timers per guest. Values are `0x89abcdef`, `0xffffffff`,
`0x0000000189abcdef` and `0xffffffff89abcdef`.

Each closed IRQ-disabled assembly window installs baseline TSC_AUX
`0x12345678`, attempts one WRMSR with Linux `EX_TYPE_WRMSR_SAFE=10`, captures
full RAX/RDX and flags, reads the resulting MSR, and restores its actual
original value before C resumes. The success status starts at zero; Linux's
existing fixup writes `-EIO` on failure. The attempted value comes from
EDX:EAX. Mode 0 zeros upper parent-register halves; mode 1 adds
`0xdecafbad` to RAX's upper half and `0x87654321` to RDX's. Thus mode 1
changes bits outside EDX:EAX while preserving the entire attempted MSR value.
Separate RDMSR reads check original/restored state. Emitted assembly confirms
full input moves and captures preceding the result read. GS stays untouched;
CPU/context samples use Linux's per-CPU accesses. Timers and worker are joined.

Results, both guest exits 0:

| Input group, per guest | Calls | AMD-vendor guest | Intel-vendor guest |
|---|---:|---|---|
| Upper 32 MSR bits zero | 64 | Success; complete value retained | Success; complete value retained |
| Upper 32 MSR bits nonzero | 64 | Success; those bits discarded | Status −5; baseline unchanged |
| Clean/dirty parent-register pairs | 64 pairs | All status/value pairs agree | All status/value pairs agree |

Across the two profiles, 64 of 128 matching input pairs differ in status and
MSR state. All 256 full RAX/RDX inputs remain unchanged through WRMSR or its
recovery, including the dirty upper halves. All original/restored MSRs equal
1. Full flag, CPU, preemption, IRQ and page-fault-disable checks pass, with
zero timeouts or semantic failures. Task preemption count is 1. Hard counts
are 65,537/65,538 with hard-IRQ mask 65,536; page-fault-disable remains zero.
The audits compare all exported fields with 386 raw semantic records per
guest, maximum message 260 characters, and verify every clean/dirty pair.
The exception vector/error code was not recorded; the status demonstrates
that the registered safe recovery ran.

Both runs retain `clocksource: Watchdog remote CPU 1 read timed out` in the
CSV and raw. The Intel-vendor boot also reports an unsupported family-23,
model-49 PMU (software events only) and unsupported intel_pstate CPU model;
those diagnostics remain in the raw log. No build warnings, guest WARNING/BUG,
unchecked-MSR warnings, assertion failures or probe timeouts occurred.

AMD task/hard median instrumented windows are 38,630/38,990 ns. Intel-vendor
successful windows have medians 38,910/39,480 ns; fault windows 38,860/40,070 ns.
Largest operation is 3,078,140 ns (AMD task); largest timer waits are
3,623,250/10,004,450 ns, including the requested 500,000 ns delay. These windows
include baseline installation, attempted write, MSR/flag/register snapshots,
restoration and clocks. Outlier causes and virtualization costs were not
traced; these are not standalone WRMSR cycles or a compiled/native comparison.

What it teaches: WRMSR consumes two low 32-bit register halves, forming a
64-bit value; unused parent bits do not justify narrowing that value. The
[Intel WRMSR reference](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2c-manual.pdf#page=574)
describes those halves and exceptions for reserved MSR bits. Frozen Linux
`b809cfaaf37b:arch/x86/kvm/x86.c`, retained in each source archive, rejects
nonzero TSC_AUX upper bits for Intel-compatible guests and otherwise truncates
them. That corroborates the observed distinction, without identifying the
host kernel's exact implementation. The compiler must preserve the full
source write and its recovery status under the configured CPU contract.
This is KVM guest-vendor evidence on AMD hardware, not execution on physical
Intel silicon. No BPF program, verifier admission, JIT, migration, NMI
protocol or memory-ordering test ran; IRQ masking does not exclude NMIs.

Raw, both retained with 13 compressed files each:
`results/px3-wrmsr-width-vendor-amd-20261010-01/` and
`results/px3-wrmsr-width-vendor-intel-20261010-01/`.
This README analyzes both; [measurements.csv](measurements.csv) contains their
266 key rows (133 each), 60,688 bytes. Host Linux is `6.8.0-124-generic`,
#124-Ubuntu. The existing guest image is read in place:
`.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`, Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, #63 SMP PREEMPT_DYNAMIC,
2026-10-03 23:25:12 UTC. Headers/source: `b809cfaaf37b`; module/image GCC
13.3.0, image GNU ld 2.42; QEMU 8.2.2, `-enable-kvm -smp 4`, AMD EPYC 7R12.
No canonical IR, BTF or image copied; no whole-image batch ran.

Reproduce sequentially from the repository root, with fresh paths:

```sh
python3 archive/experiments/proto/archive/native-abi/wrmsr-width-vendor/run.py --out results/px3-wrmsr-width-vendor-amd-<new-run>
python3 archive/experiments/proto/archive/native-abi/wrmsr-width-vendor/analyze.py --out results/px3-wrmsr-width-vendor-amd-<new-run>
python3 archive/experiments/proto/archive/native-abi/wrmsr-width-vendor/run.py --cpu-model host,vendor=GenuineIntel --out results/px3-wrmsr-width-vendor-intel-<new-run>
python3 archive/experiments/proto/archive/native-abi/wrmsr-width-vendor/analyze.py --out results/px3-wrmsr-width-vendor-intel-<new-run>
```
