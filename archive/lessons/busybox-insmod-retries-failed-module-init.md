# One BusyBox load command ran failed module initialization twice

A user-space load command is not necessarily one execution of the module's
initialization function when that function returns an error.

## What happened

The first [BAR decoding control](../../experiments/proto/archive/native-abi/device-bar-decoding-dma/analysis.md)
on 2026-10-10 issued one BusyBox `insmod /probe.ko` in its guest init script.
Its native initializer completed 48 cases / 96 joins, then returned EINVAL
for 32 assertions based on the wrong all-ones register-read expectation.
The same log contains a second DEVICE record with a new DMA allocation,
another complete 48-case sequence and another 32-failure RESULT, before
the guest reports exit 1. The printed starts are at 0.585601 and 10.360433
seconds; results are at 10.325318 and 20.090951 seconds. These are two actual
initializations, not a duplicate extraction of the same records.

## Root cause

BusyBox 1.36.1's loader tries `finit_module()` and falls back to reading the
module image and calling `init_module()` after failure. It does not restrict
that fallback to an unsupported first syscall. This source behavior explains
the observed repetition after the initializer itself returned EINVAL.
[Versioned BusyBox source](https://raw.githubusercontent.com/mirror/busybox/1_36_1/modutils/modutils.c).
The carrier copied Ubuntu's BusyBox 1.36.1 binary; syscall identities were
not traced, so the fallback attribution is a source-based inference. The
two distinct initialization records and their measurements are direct evidence.

## Options and trade-offs

Collapsing records by mode/trial would lose one complete execution and might
combine its device allocation with another's measurements. The prototype's
CSV now records an initialization ordinal within each run, preserving both
sets of 48 cases and both failures. A future diagnostic that requires exactly
one failing initialization can use an explicit syscall caller, at the cost
of that small carrier. Neither alternative changes the module's semantics
or makes its cleanup optional: an unsuccessful load can already have performed
the initializer's effects. This prototype joined all DMA before each failure.

## Decision and rule location

Report actual initializations independently of user-space command counts.
[CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest execution evidence; no product rule,
kernel path or loader policy changed. The corrected readback control succeeds
in one initialization; it does not erase or relabel the first run.

Raw `results/px3-device-bar-decoding-dma-20261010-01/` retains the compressed
original console and complete kernel archive, original module/disassembly,
failed C source and runner, host BusyBox version diagnostic and versioned
loader source. Its original gzip checksum passes. The linked README and
adjacent [156-row CSV](../../experiments/proto/archive/native-abi/device-bar-decoding-dma/measurements.csv)
retain the first run's 104 rows, including both failed initializations,
exit/error and watchdog notice, plus the corrected run's 52 rows. Native
Linux #63, GCC 13.3.0, QEMU 8.2.2 / AMD EPYC 7R12; no BPF admission claim.

## Notice it early

Count initialization starts/results in the original guest logs before
joining case identifiers. Inspect the user-space loader's error fallback,
especially when a native initializer deliberately returns an error after
performing measurements or side effects.

## Related lessons

- [Disabled BAR zero versus DMA completion](disabled-bar-zero-versus-dma-completion.md).
- [End-of-test summaries versus execution order](end-of-test-summary-versus-event-timeline.md).
