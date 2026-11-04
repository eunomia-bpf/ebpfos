# XSAVEOPT after partial-mask restore

**Question.** Does a partial restore change which active components XSAVEOPT
refreshes when current vector values and the reused destination stay equal?

**Setup.** One native module in a four-vCPU, 512 MiB KVM guest runs an
IRQ-disabled, task-side owned-FPU sequence on CPU 1. It prepares known YMM0
and MXCSR values, saves a standard or compacted seed, restores masks
0/2/4/6/7, then overwrites four saved vector words without writing registers.
Fresh reference XSAVE64 and XSAVEOPT64 back to the seed use masks 2/4/7.
Two formats × five restore masks × three save masks × two fillers × eight
trials give 480 pairs / 960 studied saves. Valid original state is restored
before C resumes; overwritten diagnostic images are never restored.

**Result.** Zero state/register/flag/context check failures; raw-byte audit
passes. After standard restore, all 192 selected vector-component instances
that the restore selected retain overwritten payload, while all 128 it did
not select refresh payload. This produces 32 mixed full-mask images with
present-state headers, current values in one vector component and filler in
the other. A zero-mask restore leads to refreshed selected payload in all
48 standard cases. All 320 selected component instances after compacted
restore refresh payload, across 240 pairs.

**What it teaches.** A last-restore event cannot be treated as marking every
component unchanged: its mask matters. Equal measured YMM0/MXCSR values do
not imply equal save effects. The paired window's minimum/median/maximum is
500/530/1,590 ns, including setup, copying, saves and restoration.

[Analysis](analysis.md), [CSV](measurements.csv) (610,101 bytes), and the
[extended restore-history lesson](../../../../../archive/lessons/xsave-memory-effects.md#xsaveopt-destination-depends-on-restore-history).
Raw: `results/px3-xsaveopt-partial-restore-20261010-01/`, compressed and retained.
No warning, watchdog notice, failed attempt or transport recovery was observed.

Guest Linux `7.1.8-00269-gb809cfaaf37b-dirty #63`, frozen module headers
`b809cfaaf37b`, GCC 13.3.0 / GNU ld 2.42, QEMU 8.2.2 with KVM, AMD EPYC 7R12;
XCR0=7, enabled size 832, AVX offset/size 576/256. Existing image read in place.
No kernel change, BPF admission, new JIT, interrupt-side FPU ownership,
fault injection or whole-image batch.

```sh
python3 experiments/proto/archive/native-abi/xsaveopt-partial-restore/run.py --out results/<new-run>
python3 experiments/proto/archive/native-abi/xsaveopt-partial-restore/analyze.py --out results/<new-run>
```

Every new run needs its own cited analysis and adjacent CSV before raw retirement.
