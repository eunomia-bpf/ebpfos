# Dense immutable pointer storage

| Compiler rule | Functions newly admitted | Differential test |
|---|---|---|
| Recognize dense pointer storage in immutable records and GEP chains; select its original constant data addresses or NULL | Scoped canonical stock: +1, `inat_get_xop_attribute` independently admits. WK containing full-run delta pending | Actual Linux body: 32,768 separate native/eBPF KVM pairs, zero differences; every opcode in all 24 valid map selections covered |

WK `162136` has zero admission losses. Its candidate rejects on
`value_size=192 off=2040 size=8`; LLVM stores the pointer array as
`<{ptr,ptr,ptr,[21 x ptr]}>`. The rule preserves allocation offsets, pointer
constants and NULL cells within the existing 32-cell limit. Memory contracts
and the pointer/prototype hold are unchanged.

The scoped baseline processes 17 instructions and rejects (-13); the repaired
body independently admits, processing 91 instructions. Translated program size
is 33→56 slots. LLVM 18.1.3/BPF v3; stock/native Linux 7.1.8 #10; separate
eBPF execution image #108; verifier unchanged. Inputs include all 6,144 valid
map/opcode combinations and invalid selectors. Native source instructions
stay intact. Host controls: 102 pairs, 18 exclusions; four existing suites pass.

Raw `results/v-pointer-table-storage-20261010/`, compressed as
`results/v-pointer-table-storage-20261010.tar.gz`, retains commands, compiler
artifacts, units, binaries and logs, including fixture/extraction mistakes.
WK cleanup removed the compiler after both guests completed; the final hash
read failed. Comparison was recovered from complete logs and the retained
plugin, without rerunning guests; the runner now reads that hash earlier.
Canonical assets remain referenced in place.
[Key CSV](POINTER-TABLE-STORAGE-20261010.csv),
[paired effective inputs/results](POINTER-TABLE-STORAGE-20261010-cases.csv).
