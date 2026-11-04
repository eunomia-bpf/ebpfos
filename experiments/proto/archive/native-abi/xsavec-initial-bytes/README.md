# XSAVEC initial state and untouched bytes

**Question.** Does a successful XSAVEC initialize every byte of its save image,
including payload for components currently in their initial state?

**Setup.** One four-vCPU, 512 MiB KVM guest runs a native Linux module on CPU 1.
In an owned task-side FPU scope, a closed, IRQ-disabled assembly sequence
prepares initial state, changed MXCSR, active XMM0, or active YMM0. It pairs
XSAVE64 and XSAVEC64 with masks 0/2/4/6/7 into separate aligned, fully mapped
pages filled with either `0x5a` or `0xa5`. Eight trials give 320 pairs / 640
studied save instructions. Original FPU state is restored before C resumes;
canary-filled diagnostic images are never restored. No kernel changes.

**Result.** All 640 saves completed, with zero state/register/flag/context
check failures. All 80 initial-state XSAVEC images changed only 16 header
bytes, including all 16 full-mask images; their payload retained the filler.
Across all states, 160 compacted saves changed only those 16 bytes. A changed
MXCSR forced the zero-valued SSE payload to be saved in 48 selected cases.
Both opcodes left all 48 reserved header bytes untouched in every save.

**What it teaches.** A save image describes which state exists; successful
saving does not initialize all image bytes. Initial-state payload may retain
old memory. Header format and selected components determine the meaning of
those bytes. Observed changed-byte counts are not a measurement of every
physical write. The full paired setup/save/restore window had a 360 ns median
(340–440 ns); this is not an isolated instruction cost or eBPF comparison.

[Analysis](analysis.md), [key data](measurements.csv) (367,036 bytes), and the
[lesson](../../../../../archive/lessons/xsave-memory-effects.md#xsavec-save-does-not-initialize-whole-image)
retain the details. Raw: `results/px3-xsavec-initial-bytes-20261010-01/`
(initial rejected host build) and `results/px3-xsavec-initial-bytes-20261010-02/`
(real KVM run), compressed and retained.

Guest Linux `7.1.8-00269-gb809cfaaf37b-dirty #63`, frozen header revision
`b809cfaaf37b`, GCC 13.3.0 / GNU ld 2.42, QEMU 8.2.2 with `-enable-kvm
-cpu host -smp 4 -m 512`, AMD EPYC 7R12; XCR0=7, enabled state size 832,
AVX offset/size 576/256, XSAVEC supported. The existing image is read in place.
This measures native task execution, without BPF admission, interrupt-side
FPU ownership, boot handoff, fault atomicity, or a universal CPU write map.

Reproduce (each new run needs its own cited analysis and CSV):

```sh
python3 experiments/proto/archive/native-abi/xsavec-initial-bytes/run.py --out results/<new-run>
python3 experiments/proto/archive/native-abi/xsavec-initial-bytes/analyze.py --out results/<new-run>
```
