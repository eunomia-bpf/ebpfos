**1,024 completed;721 compiled.** [All phase classes/owners](frontier-phases.csv).

| Phase | Leading first stop | Functions | Owner |
|---|---|---:|---|
| compile | native-boundary: outside original function lacks a checked native binding | 139 | P |
| compile | native-boundary: source ABI differs from matching-image FUNC_PROTO | 108 | P |
| compile | kernel-globals: LLVM ERROR: live Linux allocation lacks real kernel storage | 46 | U |
| compile | assembly: pointer exchange requires source alignment and typed pointer storage | 2 | V |
| compile | assembly: opcode=RDPMC; effect instruction requires its lowering: RDPMC | 1 | P |
| compile | codegen: unsupported argument ABI | 1 | V |
| compiled load | btf_prototype: native argument pointee must be scalar or a scalar-only struct | 98 | V |
| compiled load | ownership: # must be referenced or trusted | 37 | U |
| compiled load | other: # type=scalar expected=fp | 23 | V |
| compiled load | btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 22 | V |
| compiled load | other: pointer store: destination is not writable | 21 | V |
| compiled load | other: # is ptr_<type> invalid variable offset: off=#, var_off=(#; #) | 12 | V |

Raw:`results/wk-open-image-20261019T033119Z/batches/NNNN/per-function.jsonl.gz`;same published first stops,0 compiler/0 KVM calls. Compiled load includes unchecked open/argument failures;it is not a claim that every original body was verified.
