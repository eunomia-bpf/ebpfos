# INC/DEC counter equality did not preserve the following ADC

**Question.** Can a compiler replace INC/DEC with ADD/SUB by one when
the next instruction consumes carry?

**Setup.** A native module compares INC with ADD $1 and DEC with SUB $1
at 8/16/32/64 bits. Each path starts from the same complete counter,
receiver `0x1234567800000042`, and arithmetic flags. Eight counter inputs
are 0, 1, 15, 16, sign-1, sign, mask-1 and mask, where `sign=2^(width-1)`
and `mask=2^width-1`. Distinct upper bits expose partial-register writeback.
Two flag seeds, `0x895` and `0x40`, supply incoming CF 1 and 0. ADD/SAHF
seed the six arithmetic flags. PUSH/POP capture them before and after
the counter update; a real `ADCQ $0,receiver` immediately follows each
capture and consumes the update's carry without intervening flag changes.
Disassembly retains all four widths of INC/DEC, ADD/SUB by one, and every
full-width ADC consumer. Each sequence is reseeded independently.

A CPU-1-bound worker runs every pair in a preemption-disabled task and a
pinned 500-microsecond hard timer. Native C checks both full counters, all
six arithmetic flags, both receiver results and context restoration. The
separate Python analysis uses unbounded signed/unsigned arithmetic and
nibble/byte calculations to check the ordinary update, overrides CF with
its incoming value for INC/DEC, then checks the executed ADC results.

GCC 13.3.0 builds against frozen `b809cfaaf37b` headers. The existing image
is read in place: Linux `7.1.8-00269-gb809cfaaf37b-dirty #63 SMP PREEMPT_DYNAMIC`,
built 2026-10-03 23:25:12 UTC with GCC 13.3.0 / GNU ld 2.42. QEMU 8.2.2
runs real KVM with `-cpu host`, four vCPUs and 512 MiB. The guest reports
AuthenticAMD, AMD EPYC 7R12 and SAHF support. This is native execution;
no LLVM replacement, BPF compilation, verifier admission or BPF JIT ran.

**Result.** One guest completes 256 paired cases / 128 actual hard timers,
executing 512 counter updates and 512 ADC consumers. All value, flag,
receiver and context checks pass. Every pair returns the same complete
counter and agrees in OF/SF/ZF/AF/PF, but 128 differ in CF. The following
ADC produces different receiver values in exactly those 128 pairs.

| Incoming CF and boundary | Different-CF pairs | Receiver after INC/DEC | Receiver after ADD/SUB |
|---|---:|---|---|
| CF=1, ordinary update generates no carry/borrow | 112 | input+1 | input |
| CF=0, INC at mask or DEC at zero | 16 | input | input+1 |
| Incoming CF equals the ordinary update's CF | 128 | Both agree | Both agree |

For byte INC at 255 with incoming CF=0, both counters become zero.
INC has arithmetic flags `0x54`; ADD has `0x55`. Their actual ADC
receivers end in `0x42` and `0x43`, respectively. Byte DEC at zero with
CF=0 gives counter 255, flags `0x94` versus `0x95`, and the same receiver
difference. Incoming CF=1 on non-wrapping updates reverses that difference.
INC/DEC retain their incoming carry even when the counter wraps.

All 64 width-32 pairs clear the upper counter half in both paths. Byte/word
updates preserve the higher bits; 64-bit updates produce the full modular
result. The distinct receiver is always a full 64-bit register.

All calls remain on CPU 1 with explicit page-fault count zero and matching
before/after context. Task preempt count is 1. Timer counts are 65,537
(65 pairs) or 65,538 (63); every timer has `in_hardirq()`=65,536 and IRQs
disabled. All eight sequence/context medians are 40 ns, including clocks,
dispatch, seed/capture, counter update and ADC. These are not instruction
cycles or native/BPF comparisons. The 210 ns maximum remains in the CSV.
Timer-wait median is 528,710 ns (512,490–793,560), including the programmed
500,000 ns.

One `clocksource: Watchdog remote CPU 1 read timed out` notice occurs
during the hard-timer phase, between recorded 64-bit INC cases, and remains
in the CSV. Its cause was not traced. There are no build warnings, guest
BUG/WARNING, timeouts or extraction errors. The original guest archive
passes its gzip checksum. Independent analysis recomputes all 512 counter
values/flags and 512 ADC receiver values, and matches all 258 raw semantic
records field-for-field.

**What it teaches.** Counter-value equality does not permit a replacement
that changes a live carry bit. Faithful lifting must retain the prior CF
through INC/DEC while updating the other five flags. The documented
[INC](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2a-manual.pdf#page=551)
and [DEC](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2a-manual.pdf#page=385)
contracts specify that preservation. Here the difference reaches another
executed register result, not just a computed flag comparison. Memory/LOCK
forms, aliased operands, flag-consuming branches, other processors and
compiled replacements remain unmeasured.

**Evidence.** This README analyzes
`results/px3-inc-dec-carry-consumer-20261010-01/`. Compressed raw retains
build inputs/logs, module/disassembly, console, original guest archive,
commands, configuration/compiler facts and audit summary.
[Adjacent CSV](measurements.csv): 261 data rows, 84,148 bytes.
[Lesson](../../../../../archive/lessons/inc-dec-preserved-carry-reaches-next-instruction.md).
Canonical IR, BTF and images were neither copied nor changed. No whole-image
batch ran.

```sh
python3 experiments/proto/archive/native-abi/inc-dec-carry-consumer/run.py \
  --out results/px3-inc-dec-carry-consumer-<new-run>
python3 experiments/proto/archive/native-abi/inc-dec-carry-consumer/analyze.py \
  --out results/px3-inc-dec-carry-consumer-<new-run>
```
