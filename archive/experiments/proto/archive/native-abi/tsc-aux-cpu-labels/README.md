# TSC_AUX labels versus the current CPU number

Question: do RDPID and RDTSCP identify the current CPU inherently, or return
an OS-programmed label whose meaning depends on initialization?

Setup: one small native module in a four-vCPU KVM guest. Four workers run
sequentially, bound to CPUs 0–3 and joined individually. Four labels × eight
trials × task/hard-timer context on each CPU give 256 calls, including 128
pinned hard timers. Labels are zero, one, `0x12345678` and `0xffffffff`.

Each call saves the actual `MSR_TSC_AUX=0xc0000103` value with RDMSR and reads
its original RDPID result. A closed IRQ-disabled assembly window writes one
label, executes RDPID and RDTSCP, captures their full register results and
flags, and restores the original MSR before returning to C. Separate RDPID
and RDMSR reads check restoration. Linux CPU numbers are sampled through its
GS-based per-CPU access before/after the window; GS stays untouched. The
RDPID destination and full RAX/RDX/RCX parents initially contain
`0xdecafbad12345678`. Emitted assembly confirms these initializations and
captures the RDTSCP results before restoration reuses EAX/EDX/ECX. The worker
and each timer are joined before module removal.

Result, one real KVM initialization, guest exit 0:

| Installed label | Calls | RDPID / RDTSCP AUX result | Different from actual CPU | Outside four-CPU range |
|---|---:|---|---:|---:|
| 0 | 64 | 0 / 0 | 48 | 0 |
| 1 | 64 | 1 / 1 | 48 | 0 |
| `0x12345678` | 64 | `0x12345678` / `0x12345678` | 64 | 64 |
| `0xffffffff` | 64 | `0xffffffff` / `0xffffffff` | 64 | 64 |

All 256 outputs match the complete programmed unsigned label, including
zero upper bits in the RDPID destination and RDTSCP RAX/RDX/RCX parents.
All full original/restored MSR values and RDPID restoration reads agree;
the original labels are 0, 1, 2 and 3 on the respective CPUs. Full flags
agree around the two reads, with IRQs disabled. CPU, preemption, IRQ and
page-fault-disable state return unchanged. Task preemption count is 1.
Hard entries have hard-IRQ mask 65,536; counts are 65,537 (66 calls),
65,538 (61), and 65,794 (one). The last also includes the soft-IRQ bit;
this measures entry state, without tracing why that work overlapped.
No build warnings, guest warnings, BUGs, watchdog notices, timeouts or
assertion failures occurred. The independent audit matches every exported
field against all 770 raw semantic records; largest message is 209 characters.

Task/hard median instrumented windows are 20,310/20,415 ns, with ranges
17,650–38,600 / 17,720–40,570 ns. These include two WRMSRs, both studied reads,
register/flag snapshots, a restoration read and clocks. Virtualization costs
were not separated; these are not standalone instruction cycles or a
compiled/native comparison. Largest timer wait is 594,210 ns, including
the requested 500,000 ns delay.

What it teaches: the instruction result carries a software label, not a
CPU-array bound or pointer type. A this-CPU operation implemented with it
needs the OS initialization and decoding contract. Frozen Linux
`b809cfaaf37b:arch/x86/kernel/cpu/common.c:setup_getcpu()` writes a CPU/node
encoding into TSC_AUX; `arch/x86/include/asm/segment.h` places the CPU in the
low 12 bits and the node above it. Both files are retained in the raw source
archive. This guest's original node-zero labels look like bare CPU numbers,
but that equality disappears when the MSR is reprogrammed.

[Intel's system manual, section 19.17.2](https://cdrdv2-public.intel.com/858456/253669-088-sdm-vol-3b.pdf#page=189)
describes a 32-bit field initialized by privileged software.
Its [RDPID reference](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2b-manual.pdf#page=536)
identifies the source MSR, and the
[RDTSCP reference](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2b-manual.pdf#page=549)
specifies the AUX result in ECX and cleared upper register halves. The
measurements are from AMD/KVM. No BPF program, verifier admission, JIT,
CPU migration, user entry, CPU hotplug, NMI protocol or timestamp ordering
was tested. IRQ masking does not exclude NMIs.

Raw: `results/px3-tsc-aux-cpu-labels-20261010-01/` (12 compressed files,
retained). This README is its analysis; [measurements.csv](measurements.csv)
contains all 260 key rows, 49,658 bytes. The existing image is read in place:
`.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`, Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, #63 SMP PREEMPT_DYNAMIC,
2026-10-03 23:25:12 UTC. Frozen headers/source are `b809cfaaf37b`; module/image
compiler GCC 13.3.0, image linker GNU ld 2.42; QEMU 8.2.2 with
`-enable-kvm -cpu host -smp 4`, AMD EPYC 7R12. No canonical IR, BTF or image
was copied. No whole-image batch ran.

Reproduce from the repository root using a fresh results path:

```sh
python3 archive/experiments/proto/archive/native-abi/tsc-aux-cpu-labels/run.py --out results/px3-tsc-aux-cpu-labels-<new-run>
python3 archive/experiments/proto/archive/native-abi/tsc-aux-cpu-labels/analyze.py --out results/px3-tsc-aux-cpu-labels-<new-run>
```
