# XSAVEOPT and restore history

**Question.** Can XSAVEOPT skip saving active register state because it reuses
the address of an earlier restore? Does rewriting the same register value
change that decision?

**Setup.** One four-vCPU, 512 MiB KVM guest runs a native module on CPU 1.
In a closed, IRQ-disabled task-side FPU scope, it saves and restores a known
YMM0/MXCSR state, then pairs XSAVE64 into a fresh reference buffer with
XSAVEOPT64 into a fresh or reused buffer. Six histories cover intact reuse,
overwritten vector slots, reloading equal or different values, and initial
state. Masks 2/4/7, two fillers and eight trials give 288 pairs / 576 studied
saves. Original FPU state is restored before C resumes. Altered diagnostic
images are never restored; no kernel changes.

**Result.** All 576 studied saves completed, with zero register/state/flag/
context check failures. In all 48 active-state cases whose saved vector slots
were overwritten after restoring from that address, XSAVEOPT left those slots
unchanged while the header still marked state present. Reloading equal values
made the selected slots get written in all 48 matching controls; changed values
also got written in 48. All 48 fresh-destination saves stored selected values.

**What it teaches.** XSAVEOPT depends on restore history and preservation of
the reused memory image. Register values, mask and buffer size alone do not
describe its memory effects. The 560 ns median (540–630 ns) covers the complete
paired setup/save/restore window, including a 4 KiB baseline copy; it is not an
isolated opcode cost or native/eBPF comparison.

[Analysis](analysis.md), [CSV](measurements.csv) (349,179 bytes), and
[lesson](../../../../../archive/lessons/xsave-memory-effects.md#xsaveopt-destination-depends-on-restore-history).
Raw: `results/px3-xsaveopt-save-history-20261010-01/`, compressed and retained.
It includes one post-probe clock-watchdog notice and a corrected Python audit
summary-key error. No whole-image batch or BPF admission claim.

Guest Linux `7.1.8-00269-gb809cfaaf37b-dirty #63`, frozen headers
`b809cfaaf37b`, GCC 13.3.0 / GNU ld 2.42, QEMU 8.2.2 with KVM, AMD EPYC 7R12;
XCR0=7, enabled state size 832, AVX offset/size 576/256, XSAVEOPT supported.
The existing image is read in place. This control does not test faults,
interrupt-side FPU ownership, supervisor state, larger layouts or boot handoff.

```sh
python3 experiments/proto/archive/performance/xsaveopt-save-history/run.py --out results/<new-run>
python3 experiments/proto/archive/performance/xsaveopt-save-history/analyze.py --out results/<new-run>
```

Each new run needs its own cited analysis and CSV before raw retirement.
