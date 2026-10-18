**13,056 completed;7,290 compiled.** [All phase classes/owners](frontier-phases.csv).

| Phase | Leading first stop | Functions | Owner |
|---|---|---:|---|
| compile | native-boundary: outside original function lacks a checked native binding | 3,303 | P |
| compile | native-boundary: source ABI differs from matching-image FUNC_PROTO | 1,358 | P |
| compile | kernel-globals: LLVM ERROR: live Linux allocation lacks real kernel storage | 867 | U |
| compile | codegen: unsupported argument ABI | 103 | V |
| compile | assembly: pointer exchange requires source alignment and typed pointer storage | 28 | V |
| compile | codegen: BPF stack limit exceeded | 24 | U |
| compiled load | btf_prototype: native argument pointee must be scalar or a scalar-only struct | 769 | V |
| compiled load | ownership: # must be referenced or trusted | 516 | U |
| compiled load | btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 294 | V |
| compiled load | pointer_provenance: # invalid mem access 'scalar' | 250 | V |
| compiled load | other: pointer store: destination is not writable | 150 | V |
| compiled load | other: # is ptr_<type> invalid variable offset: off=#, var_off=(#; #) | 145 | V |

Raw:`results/wk-open-image-20261018T032107Z/batches/NNNN/per-function.jsonl.gz`;same published first stops,0 compiler/0 KVM calls. Compiled load includes unchecked open/argument failures;it is not a claim that every original body was verified.
