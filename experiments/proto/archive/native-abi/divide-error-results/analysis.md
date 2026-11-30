# Divide error causes and recovered registers

Question: do divide-by-zero and quotient overflow produce distinct x86
exceptions, and what happens to both dividend registers during recovery?

Setup: one native module in the existing four-vCPU, 512 MiB KVM guest.
A worker bound to CPU 1 before first wake-up executes register `DIVQ` and
`IDIVQ`: two contexts × two forms × six input families × 32 trials = 768
cases. Half execute with preemption disabled, half in actual 500 µs pinned
hard-timer callbacks. RDX:RAX holds the full 128-bit dividend; the divisor
is in a separate register. Native exception-table recovery sets status=1
without writing RAX/RDX; success returns status=0 and quotient/remainder.

A stock die-notifier observer filters the active CPU-1 probe's `DIE_TRAP` /
divide-error notification, records the original registers and context, then
returns `NOTIFY_DONE`. It neither handles the exception nor stops the chain.
Timers/worker are joined and the notifier is unregistered, waiting for readers,
before removal. No kernel entry or exception path changed.

Result: **768 cases / 384 actual hard interrupts**, guest exit zero;
expected-result failures, context errors and timeouts are zero. Each family
below has 64 cases across both contexts; dividends are full mathematical
values rather than just the low register.

| Form | Successful families | Faulting families |
|---|---|---|
| DIV | (100–131)/7; 2^64/2 → quotient 2^63; 0/7 → zero | (100–131)/0; 2^64/1; (5×2^64+7)/5 |
| IDIV | (−100…−131)/7; −2^63/1 → minimum quotient; 0/(−7) → zero | −2^63/(−1); (100–131)/0; +2^63/1 |

There are **384 successes and 384 faults**: 128 zero-divisor faults and
256 nonzero-divisor quotient overflows. Every fault has one observer entry
with trap 0, `DIE_TRAP`=8 and `SIGFPE`=8. The handler passes error argument 0
in both families; **#DE supplies no hardware error code**, so this logged
zero is not a hardware cause discriminator. Every exception frame and every
recovered output retain both original dividend registers.

Successful outputs are quotient/remainder, including 128 valid zero-result
successes. `*_lo` / `*_hi` output fields are raw RAX/RDX bits, not a combined
128-bit result. Signed outputs use two's-complement representation. Independent
Python integer arithmetic over captured 128-bit inputs validates all outputs
and quotient bounds. Arithmetic flags are undefined and are not consumed.

Every scope/callback runs on CPU 1 and preserves IRQ/preemption/hardirq and
page-fault-disable state. Tasks have preemption count 1, IRQs enabled;
callbacks have hardirq mask 65,536, IRQs disabled and preemption counts
65,537 (226) or 65,538 (158). Task exceptions have saved IF=1 but live notifier
IF=0, count 1 and no hardirq bit. Exceptions inside hard timers retain saved
IF=0 and the outer hardirq/preemption state. Page-fault-disable counts remain
zero. No build warning/error, guest BUG/WARNING or clock-watchdog record occurs.

Operation medians (ns), including clocks, bookkeeping and fault observer/recovery:

| Form / outcome | Task | Hard timer |
|---|---:|---:|
| DIV success / zero divisor / overflow | 30 / 510 / 510 | 40 / 1,475 / 1,180 |
| IDIV success / zero divisor / overflow | 30 / 520 / 520 | 40 / 1,305 / 1,280 |

Fault intervals span 500–332,670 ns; the large outlier remains recorded.
Timer waits have median 526.585 µs, range 516.750–688.300 µs, including the
requested 500 µs. These are guest-clock intervals, not isolated divide cycles
or compiled exception-entry costs.

What it teaches: a nonzero-divisor check misses quotient overflow; using only
RAX loses the high dividend word. The [Intel DIV](https://cdrdv2-public.intel.com/812383/253666-sdm-vol-2a.pdf#page=434)
and [IDIV](https://cdrdv2-public.intel.com/812383/253666-sdm-vol-2a.pdf#page=609)
references define the two-word dividend, quotient bounds and fault cases.
The [image-revision trap handler](https://github.com/eunomia-bpf/ebpfos-linux/blob/b809cfaaf37b/arch/x86/kernel/traps.c)
passes zero and reaches stock fixup after notification. The
[default fixup](https://github.com/eunomia-bpf/ebpfos-linux/blob/b809cfaaf37b/arch/x86/mm/extable.c)
redirects IP; the native continuation defines status=1.
[Lesson](../../../../../archive/lessons/divide-error-is-not-just-zero-divisor.md).

This tests native assembly, not invalid C division. No compiler lowering,
verifier/JIT, BPF program or compiled component ran; no product/kernel path
changed and no WK gain is claimed. Memory divisors, narrower forms, NMI and
concurrent register ownership were not tested. Bounded cases supply no general
arithmetic-lowering proof.

Identity: Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63, built 2026-10-03
23:25:12 UTC, GCC 13.3.0 / GNU ld 2.42; `AuthenticAMD`, AMD EPYC 7R12;
QEMU 8.2.2 (Ubuntu package), KVM, host CPU, four vCPUs. Module GCC 13.3.0 uses
frozen `b809cfaaf37b` plus image-generated headers; BusyBox 1.36.1 carries it,
with `log_buf_len=1M`. Existing image/build tools at `.build/kvm-test-kernel-x86_64/`
were read in place; no canonical IR/BTF/image was copied. Disassembly confirms
REX.W DIV/IDIV and status-only exception continuations.

Raw analyzed here: `results/px3-divide-error-results-20261010-01/` retains
**12 compressed files**: unchanged console, recovered kernel/CPU archive,
recovery metadata, module/disassembly, build log, frozen headers, config/compiler
headers, commands and summary. The exact `[    2.642518] reboot: Power down`
insertion broke base64 decoding with `Invalid base64-encoded string: number
of data characters (31437) cannot be 1 more than a multiple of 4`. No original
decoded archive existed. Removing only that insertion recovered a separate
archive with its full gzip checksum passing; no guest rerun or log loss.
[Existing transport lesson](../../../../../archive/lessons/interleaved-serial-records.md).

All 770 kernel setup/case/result records match extracted fields. Adjacent
[measurements.csv](measurements.csv) commits **775 rows / 141,500 bytes**:
all cases, setup/result, CPU/exit and exact notice, recovery and original error.
The `error` column is the numeric kernel argument in cases and decoder text
in the error record. This README analyzes the raw directory; raw stays compressed.

Reproduce: `python3 experiments/proto/archive/native-abi/divide-error-results/run.py --out
results/px3-divide-error-results-<unique-run>`; `--extract-only` reads existing
raw without another guest. No whole-image batch ran.
