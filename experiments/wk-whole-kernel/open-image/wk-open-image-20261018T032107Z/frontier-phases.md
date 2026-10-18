**6,336 completed;3,852 compiled.** [All phase classes/owners](frontier-phases.csv).

| Phase | Leading first stop | Functions | Owner |
|---|---|---:|---|
| compile | native-boundary: outside original function lacks a checked native binding | 1,190 | P |
| compile | native-boundary: source ABI differs from matching-image FUNC_PROTO | 868 | P |
| compile | kernel-globals: LLVM ERROR: live Linux allocation lacks real kernel storage | 338 | U |
| compile | codegen: unsupported argument ABI | 29 | V |
| compile | assembly: opcode=POP64r; memory instruction requires its lowering: POP64r | 13 | P |
| compile | assembly: pointer exchange requires source alignment and typed pointer storage | 12 | V |
| compiled load | btf_prototype: native argument pointee must be scalar or a scalar-only struct | 352 | V |
| compiled load | ownership: # must be referenced or trusted | 270 | U |
| compiled load | btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 133 | V |
| compiled load | other: pointer store: destination is not writable | 95 | V |
| compiled load | other: # is ptr_<type> invalid variable offset: off=#, var_off=(#; #) | 90 | V |
| compiled load | unresolved_symbol: unresolved extern or call binding | 83 | P |

Raw:`results/wk-open-image-20261018T032107Z/batches/NNNN/per-function.jsonl.gz`;same published first stops,0 compiler/0 KVM calls. Compiled load includes unchecked open/argument failures;it is not a claim that every original body was verified.
