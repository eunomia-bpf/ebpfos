# Contention from barrier scratch placement

Separate native/stock-JIT four-vCPU KVM guests; four kernel threads pinned to CPUs 0–3. One/four workers each invoke 100,000 operations; seven rounds rotate/reverse placements. Start gate outside timing; batches under RCU/preemption protection. Native `lock orq $0`; compiled atomic add-zero selects OR-zero. One 384-byte aggregate contains common, four adjacent and four 64-byte-spaced words. Both actual storage bases align modulo 64; host reports 64-byte coherency lines. Worker-indexed slots are prototype storage, not Linux per-CPU lowering.

**Result:** 21 million operations, zero return errors/value changes across nine initialized words; CPUs preserved; four-worker intervals overlap. Stock admits 19 BPF instructions/98 JIT bytes; both disassemblies retain locked OR.

| Placement | Native, one worker | Native, four | Compiled, one | Compiled, four |
|---|---:|---:|---:|---:|
| One shared word | 5.634 | 50.612 | 13.596 | 53.441 |
| Adjacent words | 5.801 | 49.414 | 13.588 | 60.647 |
| 64-byte spacing | 5.910 | 6.170 | 13.601 | 13.863 |

Seven-round median ns/worker operation: earliest start to latest finish divided by 100,000, not total operations. Includes invocation, address selection, accounting, interrupts and scheduling. Four-worker shared/isolated ratios: native 8.20, compiled 3.85. Compiled ranges: shared 53.001–57.181, adjacent 58.860–76.563, isolated 13.604–21.837 ns. Host CPU placement uncontrolled; carriers differ. No isolated instruction latency or product-speed claim.

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Isolate scratch words to reduce observed contention | 0 WK functions | Separate native/compiled KVM preserves values; timing above |

**Open:** separate words in one cache line still contend; sequential value equality does not prove ordering fidelity. Migration/nested entries untested; no authority to add writes outside source fields. [Contention lesson](../../../../../archive/lessons/locked-barrier-scratch-false-sharing.md).

First run admitted but stopped before timing: guessed `component.data` differed from libbpf's `componen.data`. ELF-section `.data` lookup repaired setup; [existing lesson](../../../../../archive/lessons/internal-data-map-section-lookup.md). [Failed raw](../../../../../results/px3-barrier-scratch-20261010-01) retained; [successful compressed raw](../../../../../results/px3-barrier-scratch-20261010-02) includes sources/build, native/BPF/JIT disassembly/bytes, consoles, verifier/kernel archives, samples/summary.

Image read in place: `.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`, Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63 (2026-10-03), GCC 13.3/GNU ld 2.42. Module uses matching current headers/configuration. Component/controller Clang 18.1.3, BPF v3, existing libbpf. No canonical copies. [Full report/reproduction](../../../../../archive/history/2026-10-10-proto-barrier-scratch-contention-rounds.md). [Preservation audit](../../../../../results/docs-cleanup-barrier-scratch-contention-20261010.tar.gz).
