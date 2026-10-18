**5,056 completed;3,035 compiled.** [All phase classes/owners](frontier-phases.csv).

| Phase | Leading first stop | Functions | Owner |
|---|---|---:|---|
| compile | native-boundary: outside original function lacks a checked native binding | 935 | P |
| compile | native-boundary: source ABI differs from matching-image FUNC_PROTO | 712 | P |
| compile | kernel-globals: LLVM ERROR: live Linux allocation lacks real kernel storage | 271 | U |
| compile | codegen: unsupported argument ABI | 23 | V |
| compile | assembly: opcode=POP64r; memory instruction requires its lowering: POP64r | 21 | P |
| compile | assembly: pointer exchange requires source alignment and typed pointer storage | 7 | V |
| compiled load | btf_prototype: native argument pointee must be scalar or a scalar-only struct | 265 | V |
| compiled load | ownership: # must be referenced or trusted | 181 | U |
| compiled load | btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 99 | V |
| compiled load | other: # is ptr_<type> invalid variable offset: off=#, var_off=(#; #) | 78 | V |
| compiled load | other: pointer store: destination is not writable | 66 | V |
| compiled load | unresolved_symbol: unresolved extern or call binding | 52 | P |

Raw:`results/wk-open-image-20261018T152115Z/batches/NNNN/per-function.jsonl.gz`;same published first stops,0 compiler/0 KVM calls. Compiled load includes unchecked open/argument failures;it is not a claim that every original body was verified.
