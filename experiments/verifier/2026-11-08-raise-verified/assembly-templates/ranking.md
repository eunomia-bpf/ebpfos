# KOperation family priority, 2026-11-13

Question: which inline-assembly family offers the largest first step toward
admitting the isolation configuration's trusted definitions?

Setup: the existing MC inventory is
`/workspaces/store/trees/edit-loop-native/raw/verified-assembly-20261112T131659Z/inline-mc.json`.
The published template/definition CSV pages beside this file contain 11,275
trusted definitions with native markers. Final diagnostics come from the
complete normal census `raw/verified-census-20261112T224011Z/entries.csv` in
the same tree: kernel c7ed17bc56, 10,308 verified entries out of 29,422.
These are retained source and verifier records, with no new guest execution
for this ranking. The committed `assembly_family_ranking` reader joins them
by definition, without function-specific selection.

Incidence overlaps across rows. A sole-family candidate has complete MC
decoding and all its nonempty source forms use that opcode; for a template
candidate, all nonempty forms use that template. Empty source barriers add
no machine opcode. The last column restricts candidates to the final
`bpf_unspec#0` diagnostic in the complete census.

| Opcode | Incident definitions | Sole-family candidates | Final-marker candidates |
|---|---:|---:|---:|
| TRAP | 3,084 | 1,323 | 810 |
| MOV64rm | 3,724 | 703 | 563 |
| LEA64r | 1,401 | 206 | 135 |
| MOV32rm | 1,201 | 84 | 65 |
| INC64m | 951 | 72 | 21 |
| INC32m | 2,510 | 66 | 51 |
| DEC32m | 2,575 | 59 | 40 |
| OR8mi | 386 | 56 | 29 |
| AND8mi | 312 | 31 | 17 |
| BTS64mr | 153 | 28 | 16 |
| CALL64pcrel32 | 2,511 | 24 | 16 |
| BTS64mi8 | 238 | 20 | 12 |
| RDMSR | 122 | 20 | 16 |
| XCHG64rm | 96 | 20 | 17 |
| CPUID | 58 | 20 | 19 |

Template identifiers refer to the exact assembly and constraint columns in
[templates.csv](templates.csv), retaining their original identifiers.

| Template | Opcodes | Incident definitions | Sole-template candidates | Final-marker candidates |
|---|---|---:|---:|---:|
| template-00116 | TRAP | 2,469 | 956 | 592 |
| template-00274 | MOV64rm | 2,812 | 635 | 513 |
| template-00115 | TRAP | 813 | 303 | 186 |
| template-00201 | LEA64r | 1,311 | 205 | 134 |
| template-00262 | MOV32rm | 1,155 | 84 | 65 |
| template-00059 | PUSHF64, POP64r | 352 | 62 | 34 |
| template-00273 | MOV64rm | 1,051 | 57 | 44 |
| template-00098 | OR8mi | 386 | 56 | 29 |
| template-00191 | INC64m | 807 | 45 | 10 |
| template-00092 | DEC32m | 238 | 36 | 25 |
| template-00095 | INC32m | 310 | 33 | 24 |
| template-00190 | INC32m | 2,266 | 31 | 25 |
| template-00081 | AND8mi | 312 | 31 | 17 |
| template-00097 | INC64m | 93 | 24 | 11 |
| template-00133 | RDMSR | 105 | 20 | 16 |

Validation: queued host job 625 passed the extended existing measurement
test in 3.45 seconds. Its ranking control distinguishes a complete opcode
family from partial decoding and missing source forms, and ignores an empty
compiler barrier when identifying the sole opcode. Raw evidence is
`/workspaces/store/queue/job-625/trials/1794537268487276964/worker.log`.

Limits: source incidence is an upper bound for prioritization. Some source
assembly is already lowered, an emitted marker may come from an inlined
body, other verifier failures can follow a newly admitted opcode, and
returning exception-handler behavior relies on Linux's source/context
invariants. None of these candidates is a new verified admission. In
particular, adding 810 or 1,323 to the whole-tree count is unjustified.

Conclusion: implement TRAP first, preserving UD2 bytes and Linux bug records
while proving its register-preserving returning continuation in the existing
KOperation expansion/restoration path. Fatal traps receive conservative
fallthrough rather than a new termination witness. Then reverify the entire
TRAP source family, then the other families, using focused checks throughout.
VERIFIED confirms the complete corpus once the family batch is finished. The
per-CPU MOV64rm family uses its real storage/BTF binding. The completed first
TRAP subset has zero final verified gain; the [opcode proof report](../kops/analysis.md)
records its actual verdicts and the private-string JIT binding failure it exposed.
