# CMPXCHG16B alignment and fault results

Question: can a fully mapped, 8-byte-aligned 16-byte operand fault, and does
exception-table recovery have the same result as an ordinary failed comparison?

Setup: one native module in a four-vCPU, 512 MiB KVM guest. A worker pinned
to CPU 1 uses a guarded, 16-byte-aligned 64-byte static allocation. The
operand is two `u64` words at offset 16 (aligned) or 24 (8 modulo 16);
both fit wholly within live, writable storage. Four modes combine these
addresses with matching or mismatching expected values. Each mode runs
64 times in task context and 64 times from an actual pinned hard-timer
callback: 512 operations and 256 interrupts. No competing writer runs.

The instruction is native `LOCK CMPXCHG16B`. A default Linux exception
entry redirects a fault to a stub that sets `fault=1` and `success=0`;
normal completion reads ZF into `success`. Thus the fault-path success value
is explicitly supplied by the stub, not an observation of architectural ZF.
Both expected-value registers are initialized before the instruction.
All cases record their input/output words, memory contents, surrounding
guards, context before/after and elapsed guest-clock time. The worker
keeps preemption disabled during each operation or timer wait, joins each
timer before reusing data, and init joins the worker before module removal.
The CPU's CX16 feature is checked before executing the instruction.

Result: final run `-02` retains **all 512 cases**, with **256 recovered
faults, 128 successful exchanges and 128 ordinary comparison failures**.
Guest exit, fixture failures, context errors, timeouts and guard changes
are all zero. Each row below occurs 64 times in each context.

| Mode | Operand alignment | Expected input | Fault / success | Memory contents afterward | Expected-register outputs |
|---|---|---|---|---|---|
| 0 | 16 bytes | Matches old words | 0 / 1 | New words | Old words |
| 1 | 16 bytes | Each old word XOR 1 | 0 / 0 | Old words | Old words |
| 2 | 8 modulo 16 | Matches old words | 1 / 0 | Old words | Input words |
| 3 | 8 modulo 16 | Each old word XOR 1 | 1 / 0 | Old words | Input words, still unequal to memory |

Task operations have CPU 1, preemption count 1, hardirq count zero and IRQs
enabled. Callbacks have CPU 1, hardirq mask 65,536 and IRQs disabled;
preemption counts are 65,537, 65,538 or 65,793 according to the interrupted
context. Every operation restores its incoming counts, CPU and IRQ state.
`pagefault_disabled()` is zero before and after every operation, including
hard callbacks. IRQ masking and that separate software flag are not
interchangeable. No sleeping page-fault resolution was needed: the operand
was mapped and the exception table recovered an instruction fault.

| Mode | Task median, ns | Hard-interrupt median, ns |
|---|---|---|
| Aligned match | 40 | 40 |
| Aligned mismatch | 40 | 40 |
| Misaligned match | 3,800 | 4,630 |
| Misaligned mismatch | 3,780 | 5,725 |

These measurements bracket the instruction, explicit result/fixup code and
two clock reads. Aligned observations range from 30 to 190 ns; faulting
observations from 3,770 to 139,910 ns. They include guest exception handling
and scheduling noise, and are neither isolated physical instruction costs
nor compiled/native cycle comparisons. Timer-wait medians by mode are
528.080/527.985/532.700/542.235 µs, including the requested 500 µs delay.

What it teaches: object bounds and ordinary word alignment do not meet
this instruction's 16-byte alignment requirement. The architectural
alignment exception is #GP, as specified in the
[Intel instruction manual, CMPXCHG8B/CMPXCHG16B](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2a-manual.pdf#page=285).
The fixture observes the exception fixup, not a separately traced vector.
The image-revision [general-protection path](https://github.com/eunomia-bpf/ebpfos-linux/blob/b809cfaaf37b/arch/x86/kernel/traps.c)
and [default exception handler](https://github.com/eunomia-bpf/ebpfos-linux/blob/b809cfaaf37b/arch/x86/mm/extable.c)
explain recovery and preservation of the expected registers.
A compiler must keep the instruction precondition and exceptional register
results; unchanged memory contents alone cannot identify a failed
comparison. [Machine-operation lesson](../../../../../archive/lessons/cmpxchg16b-alignment-versus-comparison.md).
This native control establishes no BPF admission, concurrent atomicity,
unmapped-page behavior, NMI recovery or general exception-safety proof.

Initial run `-01` reports the same completed counts and zero failures, but
its default `CONFIG_LOG_BUF_SHIFT=18` printk ring overwrote the setup and
all 64 task-mode-0 records before `dmesg` was saved. Only 448 cases remain;
those match the expected outcomes. Its invocation value is zero because
no setup record survived. The CSV records the 512/448 disagreement rather
than reconstructing missing observations. Repeating the unchanged module
with `log_buf_len=1M` produced the complete `-02` data. Both builds have no
warning/error; retained guest logs have no BUG/WARNING or clock-watchdog
notice. [Log-capacity lesson](../../../../../archive/lessons/printk-buffer-drops-completed-cases.md).

Identity: native Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63, built
2026-10-03 23:25:12 UTC, GCC 13.3.0 / GNU ld 2.42; guest `AuthenticAMD`, AMD
EPYC 7R12; QEMU 8.2.2 (Ubuntu package), KVM, host CPU, four vCPUs. Module
GCC 13.3.0 uses frozen `b809cfaaf37b` headers and image-generated headers;
the carrier uses BusyBox 1.36.1. Existing image/build tools at
`.build/kvm-test-kernel-x86_64/` were read in place. No canonical IR/BTF/image
was copied; no BPF compiler/verifier/JIT or compiled component ran, and no
product/kernel code changed. Retained disassembly has the explicit locked
16-byte compare/exchange and its normal/fault result paths.

Raw: `results/px3-cmpxchg16b-alignment-faults-20261010-01/` retains 11
compressed files; `results/px3-cmpxchg16b-alignment-faults-20261010-02/`
retains 13. They contain unchanged consoles, kernel/CPU archives, modules,
disassembly, build logs, frozen headers, config/compiler headers, commands
and summaries. The first original archive passes its complete gzip checksum.
The second also retains the original decoded archive with a failed checksum:
`[    8.027785] reboot: Power down` was inserted inside base64 despite the
zero guest exit. Removing only that notice recovered a separate archive
with a passing full checksum. The original `BadGzipFile:CRC check failed`,
notice and recovery metadata remain; parsing recovery reran no guest.
Adjacent [measurements.csv](measurements.csv) commits **971 rows / 317,838
bytes**, including all 960 retained cases, the initial log loss, both
results/exits, final setup and the transport failure/recovery. All 963
retained kernel records match their CSV values. This README analyzes both
raw directories; raw remains compressed.

Reproduce: `python3 experiments/proto/archive/native-abi/cmpxchg16b-alignment-faults/run.py
--out results/px3-cmpxchg16b-alignment-faults-<unique-run>`;
`--extract-only` analyzes existing raw without another guest.
No whole-image batch ran.
