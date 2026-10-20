**9,792 completed;5,485 compiled.** [All phase classes/owners](frontier-phases.csv).

| Phase | Leading first stop | Functions | Owner |
|---|---|---:|---|
| compile | native-boundary: outside original function lacks a checked native binding | 2,482 | P |
| compile | native-boundary: source ABI differs from matching-image FUNC_PROTO | 1,105 | P |
| compile | kernel-globals: LLVM ERROR: live Linux allocation lacks real kernel storage | 488 | U |
| compile | codegen: unsupported argument ABI | 74 | V |
| compile | types: checked NULL use: undefined pointer requires a defined source operand | 34 | V |
| compile | assembly: opcode=POP64r; memory instruction requires its lowering: POP64r | 21 | P |
| compiled load | btf_prototype: native argument pointee must be scalar or a scalar-only struct | 510 | V |
| compiled load | ownership: # must be referenced or trusted | 369 | U |
| compiled load | btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 177 | V |
| compiled load | pointer_provenance: # invalid mem access 'scalar' | 162 | V |
| compiled load | other: # type=scalar expected=fp | 119 | V |
| compiled load | other: pointer store: destination is not writable | 119 | V |

Raw:`results/wk-open-image-20261019T194106Z/batches/NNNN/per-function.jsonl.gz`;same published first stops,0 compiler/0 KVM calls. Compiled load includes unchecked open/argument failures;it is not a claim that every original body was verified.
