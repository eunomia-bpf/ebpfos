**9,600 completed;5,432 compiled.** [All phase classes/owners](frontier-phases.csv).

| Phase | Leading first stop | Functions | Owner |
|---|---|---:|---|
| compile | native-boundary: outside original function lacks a checked native binding | 2,373 | P |
| compile | native-boundary: source ABI differs from matching-image FUNC_PROTO | 1,101 | P |
| compile | kernel-globals: LLVM ERROR: live Linux allocation lacks real kernel storage | 480 | U |
| compile | codegen: unsupported argument ABI | 61 | V |
| compile | assembly: opcode=POP64r; memory instruction requires its lowering: POP64r | 21 | P |
| compile | assembly: pointer exchange requires source alignment and typed pointer storage | 21 | V |
| compiled load | btf_prototype: native argument pointee must be scalar or a scalar-only struct | 504 | V |
| compiled load | ownership: # must be referenced or trusted | 375 | U |
| compiled load | btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 181 | V |
| compiled load | pointer_provenance: # invalid mem access 'scalar' | 160 | V |
| compiled load | other: pointer store: destination is not writable | 119 | V |
| compiled load | other: # type=scalar expected=fp | 115 | V |

Raw:`results/wk-open-image-20261019T033119Z/batches/NNNN/per-function.jsonl.gz`;same published first stops,0 compiler/0 KVM calls. Compiled load includes unchecked open/argument failures;it is not a claim that every original body was verified.
