# Latched-tree lookup while an NMI interrupts its writer

**Question.** Can bounded reader steps preserve Linux's latched-tree lookup
when an NMI interrupts an odd-sequence writer, and what must survive a cut?

**Setup.** One four-vCPU KVM guest runs a native module using the Linux
latch-tree reader and per-copy insert/erase operations. Private trees have
1, 7, 31 or 127 nodes. At six writer phases, a targeted APIC NMI compares
the source reader with separate 1-, 4- and 16-action calls. A separate
control changes the full sequence by two before reader validation.
The selected cached WK failure is bpf_ksym_find: 57 function instructions,
66 load instructions, “infinite loop detected at insn 8.”
No fresh BPF load or BPF execution occurs.

**Result.** All 2,016 step comparisons in 672 actual NMIs match the source
answer and visited-node order. There are 4,992 pending returns, zero early
answer publications and zero context changes. The cursor occupies 24 bytes;
the largest lookup needs 15 one-action calls. In 224 NMIs, a wrong ordinary
odd-sequence wait exhausts 64 diagnostic polls while the latch lookup
completes. Selecting the other copy changes 40 NMI answers. All 24 full
sequence-change controls retry correctly; checking only parity accepts a
wrong old answer in all 24.

**What it teaches.** Odd selects a stable copy here; it is not a busy-writer
wait. Preserve the full sequence, copy-dependent node interpretation,
candidate and validation phase across steps. Keep the entire NMI lookup in
its interrupted context. These native controls supply semantic obligations
for a compiler cut, not stock admission, a generic lowering or a WK gain.

**Raw.** results/proto-latch-tree-nmi-reader-20261011/; compressed inputs,
failed host build, native module, KVM log/archive and scratch archive remain.
[Analysis](analysis.md) and seven adjacent CSVs retain the measured data.
Reproduce with python3 experiments/proto/archive/native-abi/latch-tree-nmi-reader/run.py --out
results/another-latch-run, followed by extract.py with the same output path.
