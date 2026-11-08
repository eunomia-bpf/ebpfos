# SC: exact subrecord identity check

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Retain native aggregate identity through constant member addresses | 0; candidate withheld | Paired C++ source analysis; KVM not run |

The LLVM 18.1.3 check covers eight APIC, clock, tracepoint, scheduler,
printk and allocator functions: **132 stores / 331 pointer values**.
Six nominal identities are recovered; **all writer classifications and
callback write-field sets are identical** (105 data stores / 109 scoped
stores). Product edits were removed. APIC and clock remain open; no new
fixture or image batch was run.

Raw: `results/sc-native-subrecord-effects-20261010/`, retained as
`results/sc-native-subrecord-effects-20261010.tar.gz` (frozen C++ sources,
paired scoped rows, commands, logs and extraction check). The canonical
IR/BTF were read in place. [Key data](native-subrecord-effects-20261010.csv).
