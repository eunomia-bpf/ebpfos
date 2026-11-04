# Nofault access across mapping and permission changes

Question: at one retained kernel virtual address, do native nofault loads and
stores and a compiled probe reader observe permission, presence and physical
page changes after explicit TLB invalidation? Can this setup expose stale
translations before invalidation?

Setup: a native module reserves one 4-KiB `vmap` mapping and owns two allocated
pages A/B, initialized through direct aliases to distinct eight-byte patterns.
It changes only this mapping's PTE, on CPU 0, through A/RW → A/RO → absent →
B/RW → A/RW. Both pages stay allocated throughout. At each transition it
observes all four CPUs before invalidation, executes `INVLPG` synchronously
on each CPU through `on_each_cpu`, then observes again. Before each round it
restores/invalidates A/RW and measures that baseline. Cleanup restores the
original PTE and invalidates before releasing either page or the mapping.
There are 16 rounds; PTE logs record 64 transitions at one unchanged address.

Each `smp_call_function_single` callback makes two observations, at local
page-fault-disable counts 0/2. An observation resets both physical patterns,
performs a native exception-table MOV load, a compiled eight-byte
`bpf_probe_read_kernel` read, then a native exception-table MOV store of a
third pattern. It records both physical destinations. CPUs are serviced
serially; this is not a concurrent page-reclamation test. Before invalidation,
either page or a fault is recorded without requiring native and helper calls
to see an identical translation. After invalidation, the current mapping's
status, value and store destination are checked on every observation.

Result: corrected real four-vCPU x86 KVM run: 1,152 native load/store pairs,
1,152 compiled reads, 864 remote observations, all in hard interrupt context
in this run, and 288 local IRQ-disabled task observations. The actual
`INVLPG` counter records 324 executions, including baseline and cleanup.
All per-call data/status and IRQ/preemption/RCU/page-fault boundary checks
pass; there are no recursion misses. For each transition, the following
counts occur separately before and after invalidation:

| Current PTE | Observations per group | Native / compiled read | Native store |
|---|---:|---|---|
| A/RO | 128 | A pattern / success | EFAULT; neither page changed |
| Absent | 128 | EFAULT: native retains sentinel, helper returns zero | EFAULT; neither page changed |
| B/RW | 128 | B pattern / success | Writes B only |
| A/RW restored | 128 | A pattern / success | Writes A only |

The initial A/RW baseline contributes another 128 observations. Both runs
show **zero stale reads or writes before invalidation**. This carrier did not
expose retained translations: it validates changing mappings and the explicit
invalidation path, but cannot establish that invalidation was necessary or
that a PTE store alone suffices. Translation retention and eviction were not
measured. No general TLB, reclamation or memory-model proof follows.

The first KVM run completed all memory/context checks but returned failure 2
because the controller assumed every remote observation was a hard interrupt.
CPU 3 had two IRQ-disabled task observations from one callback, leaving 862
hard observations. Linux's idle path can drain the queued callbacks without
a hard IPI. The corrected controller records actual context; it also changes
the invalidation count from derived dispatch count to an actual instruction
counter. Its reader remains 149 BPF instructions / 671 JIT bytes in both runs.

What it teaches: a retained address can fault, become read-only or name a
different physical page. A nofault operation must retain the source address,
status and continuation. Callback registration API does not uniquely identify
task versus hard interrupt entry. This implements no BPF store or invalidation
KOperation and tests no sleepable, NMI, cross-page or MMIO access. No timing
was measured; image/verifier/JIT remain unchanged and no whole-image batch ran.

Image: existing Linux `7.1.8-00269-gb809cfaaf37b-dirty`, #63, GCC 13.3 /
GNU ld 2.42, PREEMPT_DYNAMIC/PREEMPT_RCU. BPF v3 and C++ libbpf C API
controller: Clang 18.1.3. Both builds have no warnings. Image, BTF and libbpf
archive were read in place. Reproduce:
`python3 archive/experiments/proto/archive/native-abi/nofault-tlb-transitions/run.py --out results/<new-run>`.

Raw: `results/px3-nofault-tlb-transitions-20261010-01/` retains the failed
context-assumption run; `results/px3-nofault-tlb-transitions-20261010-02/`
retains the corrected passing run. Both contain compressed module/build,
own BPF object, serial, verifier/native instruction logs and actual admitted
bytecode/JIT; the passing run also has extracted JIT disassembly and summary.
This README analyzes both. Its neighboring [CSV](measurements.csv) contains
all 288 native/compiled case records, 128 PTE transitions, mapping metadata,
admission/size, recursion and both final verdicts (426 records, under 1 MB).
Values are final samples of 16; per-call counters cover every repetition.
Both raw runs remain retained.
