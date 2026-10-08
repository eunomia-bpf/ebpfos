# Inline assembly batch

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Bind fixed registers, ties, multiple scalar results and all 16 x86 flag conditions; share the file-assembly MC register/flags translator | Pending next WK full run; whole-module unhandled sites 21,428→21,041, functions containing nonempty asm 6,256→6,234 | 1,024 separate native/eBPF KVM pairs, zero differences; ADD/SUB results and all condition outputs; canonical stock load succeeds |
| Parse Linux SMP lock-site records in MC; expand immediate/address modifiers and assembler macro escapes | Pending next WK full run; current shared compiler unhandled sites 21,041→17,775, functions containing nonempty asm 6,234→5,848 (includes U lock-effect code) | CMPXCHG/XADD: 1,024 separate native/eBPF KVM pairs, zero differences; canonical stock load succeeds |

MC inventory: 32,837 source sites, 31,992 decoded, including empty barriers.
Largest families by sites: MOV 6,040; INC 2,853; CMPXCHG 2,836;
DEC 2,547; CALL 2,362; BT 791; XADD 788. These include source alternatives.
Failures remain explicit: 688 control-flow labels, 149 MC parse failures,
eight indirect-register constraints.

Effect semantics remain U's area; indirect BPF calls remain SC's. The new
computation path retains unsupported effects and rejects live unbound state.
WK already invokes `p-x86-lower` for every unit; no pipeline selection is needed.

Raw: `results/p-inline-batch-20261008.tar.gz` (`inventory.json`,
`whole-module-report.log`, `remaining-report.json`, constraint controls),
`results/p-inline-family-final-20261008.tar.gz` (KVM cases and verifier logs).
Two host tests cover 448 width/condition combinations and five rejection
controls. Oracle/stock admission: canonical Linux 7.1.8 #10; eBPF execution:
Linux 7.1.8-00269-gb809cfaaf37b-dirty #63. Whole-image headline remains WK's.

Latest raw: `results/p-inline-metadata-20261008.tar.gz` (all sites,
whole-module verification, three constraint/section tests and U effect controls),
`results/p-inline-atomic-kvm-20261008.tar.gz` (atomic-family KVM cases).
Exception tables, alternatives, executable data and wrong-sized SMP records
remain rejected by the single-operation handlers.
