# SMAP access flag at interrupt entry and return

Question: does a C interrupt callback inherit the interrupted x86 SMAP
access window, and does closing it at entry destroy the caller's saved state?

Setup: one native module in a four-vCPU, 512 MiB KVM guest. A worker pinned
to CPU 1 checks that SMAP is supported and CR4.SMAP is enabled, disables
preemption and local IRQs, then arms a 500 µs pinned hard timer. A bounded
assembly window leaves AC clear or executes `STAC`, enables IRQs and waits
for the actual callback. Sixty-four trials run per mode. Assembly records
flags after enabling IRQs and after interrupt return. The set-mode window
executes `CLAC`; both windows execute `CLI` before returning to C, including
on timeout. No worker C call runs with AC set. Separate clear/set windows
keep STAC and CLAC paired on the set path; no checker annotation or
suppression is used.

The callback reads live flags, `get_irq_regs()`'s saved frame and CR4.SMAP,
then computes a checksum of eight ordinary kernel words and reads flags again.
The worker cancels/joins each timer before reusing observation storage and
restores its original IRQ/preemption state. Init joins the worker before
module removal. No entry path or kernel code was changed.

Result: **128 cases / 128 actual hard interrupts**, guest exit zero;
checksum and expected-outcome failures, context errors and timeouts are zero.

| Caller mode, 64 cases each | Armed AC | Saved-frame AC | C callback AC before/after body | AC after interrupt return |
|---|---|---|---|---|
| Clear | 0 | 0 | 0 / 0 | 0 |
| Set with STAC | 1 | 1 | 0 / 0 | 1 |

CR4.SMAP remains enabled in every callback and after every restored scope.
All saved frames exist; all 128 checksums match, covering 1,024 native
kernel-word reads. Callbacks run on CPU 1 with hardirq mask 65,536 and
preemption count 65,537; the task scope's count is 1. IF is set in the armed,
saved and resumed windows and clear in the callback. CSV fields ending
`*_irq` contain **IF-bit values**, with 1 meaning enabled. Cleanup leaves
AC and IF clear before C resumes, then restores the original IF state;
ambient AC remains clear. Thus the callback's active flags differ from the
frame that interrupt return restores.

Wait medians are **535.905 / 536.050 µs** for clear/set modes, spanning
531.720–11,271.580 µs. They include the requested 500 µs timer, entry, body
work and clocks. The retained `[    3.219887] clocksource: Watchdog remote
CPU 1 read timed out` notice precedes setup. These guest-clock timings have
large scheduling outliers and are not isolated entry, STAC/CLAC or physical
interrupt costs. There are no build warning/error or guest BUG/WARNING
records; the watchdog notice remains in the CSV.

What it teaches: a saved interrupt frame describes the caller's return
state, not the current callback's access state. AC controls the SMAP override
for explicit supervisor accesses to user pages when CR4.SMAP is enabled;
[Intel STAC/CLAC instruction reference](https://cdrdv2-public.intel.com/789581/325383-sdm-vol-2abcd.pdf).
The image-revision [IDT entry assembly](https://github.com/eunomia-bpf/ebpfos-linux/blob/b809cfaaf37b/arch/x86/entry/entry_64.S)
uses `ASM_CLAC` before C, whose
[SMAP definition](https://github.com/eunomia-bpf/ebpfos-linux/blob/b809cfaaf37b/arch/x86/include/asm/smap.h)
selects CLAC on SMAP-capable CPUs. Source inspection explains the measured
normalization and return restoration; the fixture does not trace individual
entry/return instructions. Compiled entry must preserve both the active
access state and the saved return state.
[Lesson](../../../../../archive/lessons/smap-access-window-versus-interrupt-frame.md).

This is a native flag-state control. The checksum touches only kernel
memory: no user mapping, successful/denied user load, Linux user-copy helper,
page fault, syscall entry, NMI or BPF context admission was tested. AC set
alone establishes no pointer validity, page permission, lifetime or write
authority. No compiler/verifier/JIT or compiled component ran.

Identity: native Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63, built
2026-10-03 23:25:12 UTC, GCC 13.3.0 / GNU ld 2.42; guest `AuthenticAMD`, AMD
EPYC 7R12; QEMU 8.2.2 (Ubuntu package), KVM, host CPU, four vCPUs. Module
GCC 13.3.0 uses frozen `b809cfaaf37b` headers and image-generated headers;
the carrier uses BusyBox 1.36.1 and `log_buf_len=1M`. Existing image/build
tools at `.build/kvm-test-kernel-x86_64/` were read in place. No canonical
IR/BTF/image was copied; product and kernel paths are unchanged. Retained
disassembly contains the STAC/CLAC, STI/CLI and CR4-read instructions.

Raw: `results/px3-interrupt-smap-access-flag-20261010-01/` retains 11
compressed files: unchanged console, kernel/CPU archive, module, disassembly,
build log, frozen headers, config/compiler headers, commands and summary.
The original archive passes its complete gzip checksum; no recovery or
second guest was needed. All 130 kernel setup/case/result records match
their extracted CSV values. Adjacent [measurements.csv](measurements.csv)
commits **133 rows / 19,376 bytes**, including all 128 cases, setup/result,
CPU/exit and the watchdog notice. This README analyzes that raw directory;
raw remains compressed.

Reproduce: `python3 experiments/proto/archive/native-abi/interrupt-smap-access-flag/run.py --out
results/px3-interrupt-smap-access-flag-<unique-run>`; `--extract-only` analyzes
existing raw without another guest. No whole-image batch ran.
