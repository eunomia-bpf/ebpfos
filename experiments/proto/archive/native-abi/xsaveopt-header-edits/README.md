# XSAVEOPT after saved-header edits

**Question.** Can editing an image's format or state-presence header after
restore change XSAVEOPT's reuse of its saved payload?

**Setup.** A native module in one four-vCPU, 512 MiB KVM guest runs on CPU 1.
A closed, IRQ-disabled task-side FPU sequence saves/restores standard or
compacted seeds, records their headers, and overwrites four saved YMM0 words
without writing the registers. Controls retain the header, flip its format,
or clear its presence bits. A fresh reference XSAVE64 is paired with
XSAVEOPT64 back to the seed. Six modes × three masks × two fillers × eight
trials give 288 pairs / 576 studied saves. Original state is restored before
C resumes; altered diagnostic images are never restored.

**Result.** All saves completed, with zero state/register/flag/context check
failures. Setting the compacted format after a standard restore kept payload
untouched in all 48 cases; clearing it after a compacted restore still wrote
selected values in all 48. Clearing presence bits after standard restore made
XSAVEOPT set selected presence bits again in 48 cases while leaving the
payload untouched. After compacted restore, the same presence-bit edit updated
selected payload in 48 cases. The raw-byte audit passes.

**What it teaches.** Current header contents cannot substitute for the
processor's restore history. Presence bits can be updated without refreshing
payload. The full paired window had minimum/median/maximum 540/560/3,140 ns;
that includes setup, copying, both saves and restoration, not an opcode cost.

[Analysis](analysis.md), [CSV](measurements.csv) (365,388 bytes), and the
[extended restore-history lesson](../../../../../archive/lessons/xsave-memory-effects.md#xsaveopt-destination-depends-on-restore-history).
Raw: `results/px3-xsaveopt-header-edits-20261010-01/`, compressed and retained.
No build warning, guest warning, watchdog notice or failed attempt was observed.

Guest Linux `7.1.8-00269-gb809cfaaf37b-dirty #63`, frozen module headers
`b809cfaaf37b`, GCC 13.3.0 / GNU ld 2.42, QEMU 8.2.2 with KVM, AMD EPYC 7R12;
XCR0=7, enabled size 832, AVX offset/size 576/256, XSAVEOPT/XSAVEC supported.
The existing image is read in place. No kernel change, BPF admission,
interrupt-side FPU ownership, fault injection or whole-image batch.

```sh
python3 experiments/proto/archive/native-abi/xsaveopt-header-edits/run.py --out results/<new-run>
python3 experiments/proto/archive/native-abi/xsaveopt-header-edits/analyze.py --out results/<new-run>
```

Each new run needs its own cited analysis and CSV before raw retirement.
