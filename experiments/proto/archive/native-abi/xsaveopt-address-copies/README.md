# XSAVEOPT with identical copies at different addresses

**Question.** Can byte-identical saved images produce different XSAVEOPT
writes solely by changing the destination relative to the last restore address?

**Setup.** A native module runs on CPU 1 in one four-vCPU, 512 MiB KVM guest.
An IRQ-disabled task-side owned-FPU sequence prepares a standard or compacted
seed, copies its whole 4 KiB page to a second page, and restores either copy.
It overwrites four vector words in both pages without writing registers,
compares the pages, then pairs fresh XSAVE64 with XSAVEOPT64 to either copy.
Two formats × two restore sources × two destinations × three masks × two
fillers × eight trials give 384 pairs / 768 studied saves. Valid original
state is restored before C; overwritten images are never restored.

**Result.** Zero state/register/flag/context check failures; raw-byte audit
passes. Both pages match all 4 KiB in every case. After standard restore,
all 96 same-address cases retain overwritten payload and all 96 different-
address cases refresh selected words, in both directions. All 192 compacted-
history cases refresh selected words. All 192 matched destination-switch
pairs have equal measured YMM0/MXCSR, seed headers and 832-byte before images.

**What it teaches.** Equal image bytes and current register values cannot
replace the address in the processor's restore history. Changing an optimized
save's destination can change its memory effects. The full paired window's
minimum/median/maximum is 1,090/1,120/23,260 ns, including copying, comparison,
saves and restoration; it is not an isolated opcode cost.

[Analysis](analysis.md), [CSV](measurements.csv) (497,640 bytes), and the
[extended restore-history lesson](../../../../../archive/lessons/xsave-memory-effects.md#xsaveopt-destination-depends-on-restore-history).
Raw: `results/px3-xsaveopt-address-copies-20261010-01/`, compressed and retained.
CSV/raw retain one pre-probe clock watchdog notice. No build warning,
guest BUG/WARNING, failed attempt or transport recovery was observed.

Guest Linux `7.1.8-00269-gb809cfaaf37b-dirty #63`, frozen module headers
`b809cfaaf37b`, GCC 13.3.0 / GNU ld 2.42, QEMU 8.2.2 with KVM, AMD EPYC 7R12;
XCR0=7, enabled size 832, AVX offset/size 576/256. Existing image read in place.
No kernel change, verifier/JIT execution, virtual aliases, interrupt-side FPU
ownership, fault injection or whole-image batch.

```sh
python3 experiments/proto/archive/native-abi/xsaveopt-address-copies/run.py --out results/<new-run>
python3 experiments/proto/archive/native-abi/xsaveopt-address-copies/analyze.py --out results/<new-run>
```

Every new run needs its own cited analysis and adjacent CSV before raw retirement.
