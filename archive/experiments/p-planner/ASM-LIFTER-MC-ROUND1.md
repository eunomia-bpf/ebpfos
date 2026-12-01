# MC inline-asm lifter, first integration (2026-10-03)

`tools/componentizer/plan/x86_ir_pass.cpp` now calls the X86 MC parser lifter before its existing lowering table. The lifter binds a conservative scalar register/immediate constraint subset, records `MCInst`s, validates their register dataflow, and emits LLVM IR for MOV, ALU, shifts, BSF and BSR opcodes. It rejects side effects, memory operands, flags outputs, section directives, and unsupported opcodes without changing the call. The preflight lowering table remains the gate for forms not already marked ready; this first integration therefore does not widen the canonical set.

The native differential test compiled 32 original inline-asm fixtures and their lifted IR with LLVM 18.1.3, compared 100,000 seeded inputs each (including bit-scan zero edges), and passed. This is bounded testing, not a proof. BPF codegen passed for the lifted fixtures. The paired canonical run used the same 999-function image/IR, frozen table and root, and isolated P candidate (only the lifter include/call versus control). Four-vCPU real KVM with the stock verifier finished all three guest batches per arm (`F_GUEST_END`, QEMU exit 0):

| Arm | BPF compiled | Stock verifier admitted |
| --- | ---: | ---: |
| Control | 250/999 | 80/999 |
| MC lifter | 250/999 | 80/999 |

Change: **+0 compiled, +0 admitted**. Raw object, coverage and guest logs: `results/p-asm-lifter-20261003/full/`. The canonical cohort is the matching-image 999, not the older 993. Arena compat isolation is not verification.

The pinned-revision plugin builder now snapshots `asm_lifter.h` beside its P source and links LLVM MC/MCParser; an isolated pinned plugin build passed. This keeps the committed revision buildable by the canonical runner.

The raw reachable non-section MC inventory in `results/p-asm-lifter-20261003/residue/residue.tsv` is **before** existing exact rules and workstream U lowering, so its counts are ranking hints, not remaining first failures. Top parseable opcodes are:

| Opcode | Sites | BusyBox roots whose direct-call closure reaches it |
| --- | ---: | ---: |
| MOV64rm | 886 | 802 |
| DEC32m | 567 | 781 |
| CALL64pcrel32 | 552 | 776 |
| MOV32rm | 439 | 803 |
| INC32m | 437 | 777 |
| INC64m | 390 | 796 |

Next: classify forms through the same MC lifter before preflight, then extend constraint binding and IR effects to memory and `%gs`/per-CPU operands. Keep exact rules as fixtures until equivalent forms pass differential checks; section directives remain with workstream U.
