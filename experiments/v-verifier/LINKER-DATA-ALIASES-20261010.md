# Recover source linker data aliases before extraction

| Compiler rule | Functions newly admitted | Differential test |
|---|---|---|
| Resolve exact linker-map symbol assignments to the existing defined LLVM object before extraction; retain shared mutable storage | Scoped canonical stock: `jiffies_read` and `bpf_jiffies64` independently admit. WK containing full-run delta pending | Actual `jiffies_read`: 4,096 separate native/eBPF KVM pairs, zero differences; all outputs independently equal the supplied state word |

WK `132432` has zero admission losses. Its section cluster contains 16
`jiffies` candidates and two unrelated placement failures; two admissions
are confirmed here, not sixteen. Larger pointer/prototype clusters remain
held by the memory-model decision. No full-image round was run by V.

The source map assigns `jiffies = jiffies_64`; both native symbols have address
`ffffffff81a07a40`. LLVM has an external declaration and an eight-byte defined
mutable object with initializer 4294892296. Preparation resolves that exact
storage identity before splitting functions. It preserves volatile loads,
initializers and existing writes. The component linker's storage compatibility
check is shared; numeric boundaries, offset expressions, unavailable objects,
conflicting assignments and incompatible types supply no alias here. Per-CPU
lowering and memory contracts are unchanged.

Both scoped baselines fail libbpf opening on unresolved `jiffies` (-2).
The repaired objects load with named independent global success markers:
7/26 translated and 6/20 processed instructions respectively. LLVM 18.1.3/BPF
v3; canonical stock/native Linux 7.1.8 #10, separate eBPF execution image #108;
verifier semantics and limits unchanged. Host controls: 260 pairs, 15 exclusions,
seven existing component-link controls; final extracted units are byte-identical
to the tested units.

Raw `results/v-linker-data-aliases-20261010.tar.gz` retains the initial missing
libbpf-header build, the unlowered-ABI differential refusal (4,096 native cases,
zero BPF cases), corrected commands, serial logs, verifier records, derived
units and binaries. An older frozen reader rejects the new option; WK retains
its recorded interface. Canonical IR/BTF/images/map remain referenced in place.
[Key CSV](LINKER-DATA-ALIASES-20261010.csv),
[paired cases](LINKER-DATA-ALIASES-20261010-cases.csv).
