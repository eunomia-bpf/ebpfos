**896 completed;675 compiled.** [All phase classes/owners](frontier-phases.csv).

| Phase | Leading first stop | Functions | Owner |
|---|---|---:|---|
| compile | native-boundary: outside original function lacks a checked native binding | 117 | P |
| compile | native-boundary: source ABI differs from matching-image FUNC_PROTO | 83 | P |
| compile | kernel-globals: LLVM ERROR: live Linux allocation lacks real kernel storage | 18 | U |
| compile | assembly: pointer exchange requires source alignment and typed pointer storage | 2 | V |
| compile | codegen: unsupported argument ABI | 1 | V |
| compiled load | btf_prototype: native argument pointee must be scalar or a scalar-only struct | 93 | V |
| compiled load | ownership: # must be referenced or trusted | 36 | U |
| compiled load | btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 22 | V |
| compiled load | other: pointer store: destination is not writable | 21 | V |
| compiled load | other: # type=scalar expected=fp | 20 | V |
| compiled load | other: # is ptr_<type> invalid variable offset: off=#, var_off=(#; #) | 17 | V |

Raw:`results/wk-open-image-20261018T032107Z/batches/NNNN/per-function.jsonl.gz`;same published first stops,0 compiler/0 KVM calls. Compiled load includes unchecked open/argument failures;it is not a claim that every original body was verified.
