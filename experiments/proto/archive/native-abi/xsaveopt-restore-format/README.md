# XSAVEOPT after standard and compacted restores

**Question.** Does restoring a compacted image change XSAVEOPT's reuse of that
same destination, even when the measured register values are unchanged?

**Setup.** One native module in a four-vCPU, 512 MiB KVM guest runs on CPU 1.
Standard XSAVE64 or compacted XSAVEC64 produces a seed, and XRSTOR64 restores
it. The probe pairs a fresh reference XSAVE64 with XSAVEOPT64 back to the seed.
Each format has overwritten saved slots, intact slots, and overwritten slots
plus an equal-value YMM0 reload. Masks 2/4/7, two fillers and eight trials give
288 pairs / 576 studied saves. A closed, IRQ-disabled task-side FPU sequence
restores original state before C resumes. Altered images are never restored.

**Result.** All studied saves completed with zero state/register/flag/context
failures. All 48 overwritten cases after standard restore kept the filler;
all 48 after compacted restore wrote the selected register values. Reloading
equal values wrote selected slots in all 96 controls across both formats.
Every one of the 144 matched format pairs had equal pre-save YMM0/MXCSR.
XSAVEOPT retained XCOMP_BV, including its compacted format bit.

**What it teaches.** Restore format is part of optimized-save history. A
same-address save and present-state header do not promise refreshed payload.
XSAVEOPT also does not convert the header to standard format. This guest has
only one extended component, so its standard/compacted AVX offsets coincide.
The full paired window had minimum/median/maximum 540/560/20,130 ns; it includes
setup, both saves, baseline copy and restoration, not an isolated opcode cost.

[Analysis](analysis.md), [CSV](measurements.csv) (362,530 bytes), and the
[extended restore-history lesson](../../../../../archive/lessons/xsave-memory-effects.md#xsaveopt-destination-depends-on-restore-history).
Raw: `results/px3-xsaveopt-restore-format-20261010-01/`, compressed and retained,
including a guest clock-watchdog notice during the probe. No whole-image batch.

Guest Linux `7.1.8-00269-gb809cfaaf37b-dirty #63`, frozen module headers
`b809cfaaf37b`, GCC 13.3.0 / GNU ld 2.42, QEMU 8.2.2 with KVM, AMD EPYC 7R12;
XCR0=7, enabled size 832, AVX offset/size 576/256, XSAVEOPT/XSAVEC supported.
The existing image was read in place. No kernel change, BPF load, verifier/JIT,
fault injection, interrupt-side FPU ownership or eBPF bootstrap is studied.

```sh
python3 experiments/proto/archive/native-abi/xsaveopt-restore-format/run.py --out results/<new-run>
python3 experiments/proto/archive/native-abi/xsaveopt-restore-format/analyze.py --out results/<new-run>
```

Each new run needs its own cited analysis and CSV before raw retirement.
