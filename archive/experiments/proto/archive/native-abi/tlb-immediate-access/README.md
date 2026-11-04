# Immediate access after changing a warmed translation

Question: can a tightly adjacent native warm/PTE-change/access sequence expose
cached translation effects that the earlier callback-separated control missed?
Does a memory barrier provide the same result as address invalidation?

Setup: each of four vCPUs has a separate test-owned 4-KiB `vmap` address and
two allocated backing pages A/B with distinct eight-byte patterns. One native
assembly block reads and writes through A/RW to warm translation, writes the
PTE to A/RO, absent or B/RW, executes `MFENCE`, optionally executes `INVLPG`,
then attempts exception-table MOV load/store operations. It restores the
original PTE, fences and invalidates before returning. No calls or unrelated
loads intervene in the studied sequence; saved module disassembly confirms
it. The store writes a third pattern, and direct aliases record which physical
page changed. Both pages remain allocated throughout.

The module runs 128 repetitions per target/invalidation/count combination on
each CPU. SMP callbacks run serially, with IRQs disabled and local page-fault
counts 0/2; actual hard interrupt context is recorded. All CPUs invalidate all
four restored mappings before cleanup. The image, verifier and JIT are
unchanged. This is a native machine-operation control; no BPF component or
new verifier/JIT was built. No whole-image batch ran.

Result: one real four-vCPU x86 KVM run delivered 6,144 native load/store pairs:
4,608 observations in hard interrupt context and 1,536 local IRQ-disabled
task observations. All warm-value, classified result, physical destination,
explicit-invalidation and IRQ/preemption/RCU/page-fault boundary checks pass.
All 3,072 observations with `INVLPG` match the new PTE. The unflushed controls
expose 2,047 stale loads and 3,071 stale stores relative to that PTE.

| New PTE | Immediate invalidation | Calls | Load outcome | Store outcome |
|---|---|---:|---|---|
| A/RO | None | 1,024 | A: 1,024 | Writes A: 1,024 |
| A/RO | INVLPG | 1,024 | A: 1,024 | EFAULT: 1,024 |
| Absent | None | 1,024 | A: 1,023; EFAULT: 1 | Writes A: 1,023; EFAULT: 1 |
| Absent | INVLPG | 1,024 | EFAULT: 1,024 | EFAULT: 1,024 |
| B/RW | None | 1,024 | A: 1,024 | Writes A: 1,024 |
| B/RW | INVLPG | 1,024 | B: 1,024 | Writes B: 1,024 |

Failed loads retain the native sentinel; failed stores leave both page words
unchanged. Successful stores change only the classified destination. A/RO
reads cannot distinguish stale permissions because both translations read A;
their writes expose the difference. One unflushed absent case observes the
current PTE; its cause is unestablished. Retention is not guaranteed, so the
negative control records both stale and fresh outcomes.

What it teaches: ordering a page-table store with `MFENCE` does not invalidate
a warmed translation. The old permission and physical destination can remain
effective until an address invalidation. The earlier control's zero stale
results do not establish immediate PTE visibility. This stronger control
differs in warming, CPU-local PTE changes and intervening work; it does not
isolate why the earlier setup missed retention. This tests native eight-byte
accesses, not compiled KOperations, concurrent shootdown completion, freed-page
reuse, NMI or other architectures. No access or invalidation timing was measured.

Image: existing Linux `7.1.8-00269-gb809cfaaf37b-dirty`, #63, GCC 13.3 /
GNU ld 2.42, PREEMPT_DYNAMIC/PREEMPT_RCU. C++ controller: Clang 18.1.3.
Both module and strict static C++ build have no warnings. CR0.WP is enabled;
raw CR0/CR4 and PTE values are in the CSV. Image was read in place. Reproduce:
`python3 archive/experiments/proto/archive/native-abi/tlb-immediate-access/run.py --out results/<new-run>`.

Raw: `results/px3-tlb-immediate-access-20261010-01/` retains compressed module,
controller, build/native disassembly, serial and kernel log, plus commands
and summary. This README analyzes the run; its neighboring
[key CSV](measurements.csv) contains all 48 case records, four mapping records
and final verdict (53 records, 9,775 bytes). Values are the final samples of
128; per-call counters record every outcome and context check. Raw remains
retained. The module's mappings and pages were restored and released normally.
