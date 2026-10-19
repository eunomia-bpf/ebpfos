**8,512 completed;4,986 compiled.** [All phase classes/owners](frontier-phases.csv).

| Phase | Leading first stop | Functions | Owner |
|---|---|---:|---|
| compile | native-boundary: outside original function lacks a checked native binding | 1,842 | P |
| compile | native-boundary: source ABI differs from matching-image FUNC_PROTO | 1,072 | P |
| compile | kernel-globals: LLVM ERROR: live Linux allocation lacks real kernel storage | 433 | U |
| compile | codegen: unsupported argument ABI | 43 | V |
| compile | assembly: opcode=POP64r; memory instruction requires its lowering: POP64r | 21 | P |
| compile | assembly: pointer exchange requires source alignment and typed pointer storage | 14 | V |
| compiled load | btf_prototype: native argument pointee must be scalar or a scalar-only struct | 485 | V |
| compiled load | ownership: # must be referenced or trusted | 359 | U |
| compiled load | btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 159 | V |
| compiled load | pointer_provenance: # invalid mem access 'scalar' | 123 | V |
| compiled load | other: pointer store: destination is not writable | 118 | V |
| compiled load | other: # type=scalar expected=fp | 106 | V |

Raw:`results/wk-open-image-20261019T033119Z/batches/NNNN/per-function.jsonl.gz`;same published first stops,0 compiler/0 KVM calls. Compiled load includes unchecked open/argument failures;it is not a claim that every original body was verified.
