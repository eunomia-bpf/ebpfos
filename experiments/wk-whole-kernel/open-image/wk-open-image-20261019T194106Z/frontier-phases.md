**8,448 completed;4,950 compiled.** [All phase classes/owners](frontier-phases.csv).

| Phase | Leading first stop | Functions | Owner |
|---|---|---:|---|
| compile | native-boundary: outside original function lacks a checked native binding | 1,826 | P |
| compile | native-boundary: source ABI differs from matching-image FUNC_PROTO | 1,066 | P |
| compile | kernel-globals: LLVM ERROR: live Linux allocation lacks real kernel storage | 431 | U |
| compile | codegen: unsupported argument ABI | 41 | V |
| compile | types: checked NULL use: undefined pointer requires a defined source operand | 31 | V |
| compile | assembly: opcode=POP64r; memory instruction requires its lowering: POP64r | 21 | P |
| compiled load | btf_prototype: native argument pointee must be scalar or a scalar-only struct | 481 | V |
| compiled load | ownership: # must be referenced or trusted | 348 | U |
| compiled load | btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 153 | V |
| compiled load | pointer_provenance: # invalid mem access 'scalar' | 120 | V |
| compiled load | other: pointer store: destination is not writable | 118 | V |
| compiled load | other: # type=scalar expected=fp | 106 | V |

Raw:`results/wk-open-image-20261019T194106Z/batches/NNNN/per-function.jsonl.gz`;same published first stops,0 compiler/0 KVM calls. Compiled load includes unchecked open/argument failures;it is not a claim that every original body was verified.
