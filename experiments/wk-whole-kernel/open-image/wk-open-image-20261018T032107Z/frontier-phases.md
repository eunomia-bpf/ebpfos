**7,680 completed;4,507 compiled.** [All phase classes/owners](frontier-phases.csv).

| Phase | Leading first stop | Functions | Owner |
|---|---|---:|---|
| compile | native-boundary: outside original function lacks a checked native binding | 1,635 | P |
| compile | native-boundary: source ABI differs from matching-image FUNC_PROTO | 1,008 | P |
| compile | kernel-globals: LLVM ERROR: live Linux allocation lacks real kernel storage | 427 | U |
| compile | codegen: unsupported argument ABI | 33 | V |
| compile | assembly: opcode=POP64r; memory instruction requires its lowering: POP64r | 13 | P |
| compile | assembly: pointer exchange requires source alignment and typed pointer storage | 13 | V |
| compiled load | btf_prototype: native argument pointee must be scalar or a scalar-only struct | 406 | V |
| compiled load | ownership: # must be referenced or trusted | 329 | U |
| compiled load | btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 147 | V |
| compiled load | other: pointer store: destination is not writable | 114 | V |
| compiled load | other: # is ptr_<type> invalid variable offset: off=#, var_off=(#; #) | 113 | V |
| compiled load | unresolved_symbol: unresolved extern or call binding | 94 | P |

Raw:`results/wk-open-image-20261018T032107Z/batches/NNNN/per-function.jsonl.gz`;same published first stops,0 compiler/0 KVM calls. Compiled load includes unchecked open/argument failures;it is not a claim that every original body was verified.
