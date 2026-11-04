# XSAVEOPT through virtual aliases of one page

**Question.** Does using a different virtual address change XSAVEOPT's reuse
when restore and save access the same physical saved-state page?

**Setup.** A native module runs on CPU 1 in one four-vCPU, 512 MiB KVM guest.
A direct mapping and writable `vmap` mapping resolve to the same page frame.
An IRQ-disabled task-side owned-FPU sequence prepares a standard or compacted
seed, restores through either mapping, overwrites four saved vector words
without writing registers, and pairs fresh XSAVE64 with XSAVEOPT64 through
either mapping. Two formats × two restore addresses × two save addresses ×
three masks × two fillers × eight trials give 384 pairs / 768 studied saves.
Valid original state is restored before C; overwritten images are never restored.

**Result.** Zero state/register/flag/context check failures; raw-byte audit
passes. Both mappings report page frame 8936 and compare equal over all 4 KiB
before and after each pair. All 96 standard same-address cases retain the
overwritten payload; all 96 different-address cases refresh selected words,
in both directions. All 192 compacted-history cases refresh selected words.
All 192 matched address-switch pairs retain equal measured YMM0/MXCSR, seed
headers and 832-byte before images.

**What it teaches.** Physical-page equality cannot replace the virtual address
in restore history. Redirecting a save through an alias can change its memory
effects. The full paired window's minimum/median/maximum is 1,050/1,100/1,900 ns,
including preparation, before comparison/copy, saves and restoration.

[Analysis](analysis.md), [CSV](measurements.csv) (499,635 bytes), and the
[extended restore-history lesson](../../../../../archive/lessons/xsave-memory-effects.md#xsaveopt-destination-depends-on-restore-history).
Raw: `results/px3-xsaveopt-virtual-aliases-20261010-01/`, compressed and retained.
CSV/raw retain one pre-probe clock watchdog notice. No build warning,
guest BUG/WARNING, failed attempt or transport recovery was observed.

Guest Linux `7.1.8-00269-gb809cfaaf37b-dirty #63`, frozen module headers
`b809cfaaf37b`, GCC 13.3.0 / GNU ld 2.42, QEMU 8.2.2 with KVM, AMD EPYC 7R12;
XCR0=7, enabled size 832, AVX offset/size 576/256. Existing image read in place.
No kernel change, verifier/JIT execution, remapping, interrupt-side FPU
ownership, fault injection or whole-image batch.

```sh
python3 experiments/proto/archive/native-abi/xsaveopt-virtual-aliases/run.py --out results/<new-run>
python3 experiments/proto/archive/native-abi/xsaveopt-virtual-aliases/analyze.py --out results/<new-run>
```

Every new run needs its own cited analysis and adjacent CSV before raw retirement.
