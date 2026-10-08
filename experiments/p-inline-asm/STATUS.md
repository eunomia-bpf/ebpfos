# Inline assembly batch

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Bind fixed registers, ties, multiple scalar results and all 16 x86 flag conditions; share the file-assembly MC register/flags translator | Pending next WK full run; whole-module unhandled sites 21,428→21,041, functions containing nonempty asm 6,256→6,234 | 1,024 separate native/eBPF KVM pairs, zero differences; ADD/SUB results and all condition outputs; canonical stock load succeeds |

MC inventory: 32,837 source sites, 28,165 decoded, including empty barriers.
Largest families by sites: MOV 3,529; INC 2,853; CMPXCHG 2,828;
DEC 2,547; CALL 2,120; BT 791; XADD 787. These include source alternatives.
Failures remain explicit: 3,904 template expansions, 688 control-flow labels,
72 MC parse failures, eight indirect-register constraints.

Effect semantics remain U's area; indirect BPF calls remain SC's. The new
computation path retains unsupported effects and rejects live unbound state.
WK already invokes `p-x86-lower` for every unit; no pipeline selection is needed.

Raw: `results/p-inline-batch-20261008.tar.gz` (`inventory.json`,
`whole-module-report.log`, `remaining-report.json`, constraint controls),
`results/p-inline-family-final-20261008.tar.gz` (KVM cases and verifier logs).
Two host tests cover 448 width/condition combinations and five rejection
controls. Oracle/stock admission: canonical Linux 7.1.8 #10; eBPF execution:
Linux 7.1.8-00269-gb809cfaaf37b-dirty #63. Whole-image headline remains WK's.
