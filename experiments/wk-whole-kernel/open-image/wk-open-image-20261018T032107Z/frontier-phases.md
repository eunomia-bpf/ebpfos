**8,128 completed;4,767 compiled.** [All phase classes/owners](frontier-phases.csv).

| Phase | Leading first stop | Functions | Owner |
|---|---|---:|---|
| compile | native-boundary: outside original function lacks a checked native binding | 1,756 | P |
| compile | native-boundary: source ABI differs from matching-image FUNC_PROTO | 1,048 | P |
| compile | kernel-globals: LLVM ERROR: live Linux allocation lacks real kernel storage | 445 | U |
| compile | codegen: unsupported argument ABI | 40 | V |
| compile | assembly: opcode=POP64r; memory instruction requires its lowering: POP64r | 13 | P |
| compile | assembly: pointer exchange requires source alignment and typed pointer storage | 13 | V |
| compiled load | btf_prototype: native argument pointee must be scalar or a scalar-only struct | 453 | V |
| compiled load | ownership: # must be referenced or trusted | 350 | U |
| compiled load | btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 152 | V |
| compiled load | pointer_provenance: # invalid mem access 'scalar' | 119 | V |
| compiled load | other: # is ptr_<type> invalid variable offset: off=#, var_off=(#; #) | 114 | V |
| compiled load | other: pointer store: destination is not writable | 114 | V |

Raw:`results/wk-open-image-20261018T032107Z/batches/NNNN/per-function.jsonl.gz`;same published first stops,0 compiler/0 KVM calls. Compiled load includes unchecked open/argument failures;it is not a claim that every original body was verified.
