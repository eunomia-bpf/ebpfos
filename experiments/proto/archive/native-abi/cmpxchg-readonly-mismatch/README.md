# Compare/exchange mismatch through a read-only mapping

Question: does an expected value that differs from memory let compare/exchange
use a readable but non-writable destination?

Setup: a native module in a four-vCPU, 512 MiB KVM guest maps one allocated
page twice with `vmap`: PAGE_KERNEL and PAGE_KERNEL_RO. Setup records present
4-KiB mappings of the same physical page, writable/read-only PTE bits,
CR0.WP enabled, CX16 supported and both bases 16-byte aligned. The operand
is at offset 16 inside a guarded 64-byte window. Resetting uses the writable
alias before every trial; selected operation addresses remain fixed throughout
each call. Ordinary loads read both old words through the selected address
before executing either `LOCK CMPXCHGQ` (8 bytes) or `LOCK CMPXCHG16B`.

Four modes combine writable/read-only destinations with matching/mismatching
expected values. Each runs 32 times for each width in task context and an
actual pinned hard-timer callback. A worker pinned to CPU 1 disables
preemption during operations or timer waits, joins each timer before reusing
storage, and is joined by init. The stock `exceptions:page_fault_kernel`
tracepoint records faults at the active operand on CPU 1, including the
hardware error code. It is unregistered and synchronized before mappings
or module code can be freed. No competing writer or permission change runs.

A default Linux exception-table entry redirects a fault to a stub that sets
`fault=1` and `success=0`. Normal completion copies ZF to `success`. Fault-path
success is software status, not measured architectural ZF. Expected registers
are initialized. For the 8-byte instruction, `output_hi` is unchanged C
bookkeeping, not an instruction result; the adjacent high memory word must
remain old even on success.

Result: **512 cases / 256 actual hard interrupts**, guest exit zero;
**256 permission faults, 128 exchanges and 128 ordinary mismatches**.
All setup, expected-value, alias, guard, context and timeout checks pass.
Each row below has 128 cases, 32 for each width/context combination.

| Mode | Destination | Expected input | Fault / success | Selected memory and read-only alias | Instruction's expected-register result |
|---|---|---|---|---|---|
| 0 | Writable | Matches | 0 / 1 | New value within instruction width | Old value |
| 1 | Writable | Mismatches | 0 / 0 | Old value | Old value |
| 2 | Read-only | Matches | 1 / 0 | Old value | Input value |
| 3 | Read-only | Mismatches | 1 / 0 | Old value | Input value, still different from memory |

All 1,024 ordinary word reads before the instructions match the reset
values, including every read-only case. Every read-only operation produces
exactly one page-fault trace record with error code **3**: supervisor write
access denied by page protection. Writable cases produce no such record.
Fault trace callbacks run with IRQs disabled on CPU 1, with hardirq mask
zero for task faults and 65,536 for interrupt faults. Thus all **128
read-only mismatches** attempt a write-class access despite unchanged bytes.
[Image-revision error-code definitions](https://github.com/eunomia-bpf/ebpfos-linux/blob/b809cfaaf37b/arch/x86/include/asm/trap_pf.h).

Task operations have preemption count 1, IRQs enabled and no hardirq count;
timer callbacks have count 65,537 or 65,538 and IRQs disabled. Every operation
retains its incoming CPU, preemption/hardirq counts and IRQ state;
`pagefault_disabled()` is zero before and after all calls. Recovery of these
mapped permission faults needs no sleeping memory allocation or user-fault
resolution. This is a native context control, not a general exception-safety
proof or permission to sleep in an interrupt.

| Instruction | Writable match/mismatch median, ns in either context | Read-only task match / mismatch, ns | Read-only hardirq match / mismatch, ns |
|---|---|---|---|
| CMPXCHGQ | 40 / 40 | 570 / 460 | 980 / 945 |
| CMPXCHG16B | 40 / 40 | 470 / 470 | 1,015 / 1,080 |

Elapsed measurements include width selection, the instruction/result code,
active-observation bookkeeping and clock reads; faulting calls also include
exception recovery and the native trace observer. Writable observations span
30–220 ns; faulting ones 450–132,880 ns. Timer waits span
512.850–11,531.020 µs, including the requested 500 µs delay. A retained
`[    2.372082] clocksource: Watchdog remote CPU 1 read timed out` notice
precedes setup. These are guest-clock observations with substantial scheduling
outliers, not isolated instruction cycles, physical latency or compiled/native
performance comparisons. No compiler warning/error or guest BUG/WARNING
was found.

What it teaches: compare failure still needs the destination's write
permission. A writable alias does not authorize the same operation through
a read-only address. Replacing a known mismatch with an ordinary load would
lose the measured write-protection fault and change expected-register results.
The [Intel instruction manual, CMPXCHG and CMPXCHG8B/CMPXCHG16B](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2a-manual.pdf#page=283)
explains the write cycle on both comparison outcomes; this control observes
permission checks and bytes, not bus cycles. Stock Linux's
[page-fault path](https://github.com/eunomia-bpf/ebpfos-linux/blob/b809cfaaf37b/arch/x86/mm/fault.c)
and [default fixup handler](https://github.com/eunomia-bpf/ebpfos-linux/blob/b809cfaaf37b/arch/x86/mm/extable.c)
explain recovery without clearing the initialized expected registers.
[Lesson](../../../../../archive/lessons/compare-mismatch-still-needs-write-permission.md).

Identity: native Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63, built
2026-10-03 23:25:12 UTC, GCC 13.3.0 / GNU ld 2.42; guest `AuthenticAMD`, AMD
EPYC 7R12; QEMU 8.2.2 (Ubuntu package), KVM, host CPU, four vCPUs. Module
GCC 13.3.0 uses frozen `b809cfaaf37b` headers and image-generated headers;
the carrier uses BusyBox 1.36.1 and `log_buf_len=1M`. Existing image/build tools
at `.build/kvm-test-kernel-x86_64/` were read in place. No canonical IR/BTF/image
was copied; no BPF compiler/verifier/JIT or compiled component ran. Product
and kernel code are unchanged. No concurrent atomicity, unmapped page,
permission-transition, MMIO or NMI behavior was tested.

Raw: `results/px3-cmpxchg-readonly-mismatch-20261010-01/` retains 11
compressed files: unchanged console, full kernel/CPU archive, module,
disassembly, build log, frozen headers, config/compiler headers, commands
and summary. The original archive passes its complete gzip checksum; no
transport recovery or second guest was needed. The kernel log retains all
514 setup/case/result records, which match every extracted CSV value.
Adjacent [measurements.csv](measurements.csv) commits **517 rows / 220,185
bytes**, including all 512 cases, setup/result, CPU/exit and the clock-watchdog
notice. This README analyzes that raw directory; raw remains compressed.

Reproduce: `python3 experiments/proto/archive/native-abi/cmpxchg-readonly-mismatch/run.py --out
results/px3-cmpxchg-readonly-mismatch-<unique-run>`; `--extract-only` reads
existing raw without another guest. No whole-image batch ran.
