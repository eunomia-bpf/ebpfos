**6,592 completed;4,001 compiled.** [All phase classes/owners](frontier-phases.csv).

| Phase | Leading first stop | Functions | Owner |
|---|---|---:|---|
| compile | native-boundary: outside original function lacks a checked native binding | 1,257 | P |
| compile | native-boundary: source ABI differs from matching-image FUNC_PROTO | 901 | P |
| compile | kernel-globals: LLVM ERROR: live Linux allocation lacks real kernel storage | 345 | U |
| compile | codegen: unsupported argument ABI | 29 | V |
| compile | assembly: opcode=POP64r; memory instruction requires its lowering: POP64r | 13 | P |
| compile | assembly: pointer exchange requires source alignment and typed pointer storage | 12 | V |
| compiled load | btf_prototype: native argument pointee must be scalar or a scalar-only struct | 362 | V |
| compiled load | ownership: # must be referenced or trusted | 287 | U |
| compiled load | btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 137 | V |
| compiled load | other: pointer store: destination is not writable | 98 | V |
| compiled load | other: # is ptr_<type> invalid variable offset: off=#, var_off=(#; #) | 94 | V |
| compiled load | unresolved_symbol: unresolved extern or call binding | 87 | P |

Raw:`results/wk-open-image-20261018T032107Z/batches/NNNN/per-function.jsonl.gz`;same published first stops,0 compiler/0 KVM calls. Compiled load includes unchecked open/argument failures;it is not a claim that every original body was verified.
