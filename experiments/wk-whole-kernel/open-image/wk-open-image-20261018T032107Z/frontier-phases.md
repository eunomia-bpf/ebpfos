**1,600 completed;1,018 compiled.** [All phase classes/owners](frontier-phases.csv).

| Phase | Leading first stop | Functions | Owner |
|---|---|---:|---|
| compile | native-boundary: outside original function lacks a checked native binding | 326 | P |
| compile | native-boundary: source ABI differs from matching-image FUNC_PROTO | 156 | P |
| compile | kernel-globals: LLVM ERROR: live Linux allocation lacks real kernel storage | 86 | U |
| compile | assembly: pointer exchange requires source alignment and typed pointer storage | 4 | V |
| compile | assembly: opcode=RDPMC; effect instruction requires its lowering: RDPMC | 3 | P |
| compile | codegen: BPF stack limit exceeded | 3 | U |
| compiled load | btf_prototype: native argument pointee must be scalar or a scalar-only struct | 100 | V |
| compiled load | ownership: # must be referenced or trusted | 44 | U |
| compiled load | btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 25 | V |
| compiled load | other: # is ptr_<type> invalid variable offset: off=#, var_off=(#; #) | 23 | V |
| compiled load | other: pointer store: destination is not writable | 23 | V |
| compiled load | other: # type=scalar expected=fp | 22 | V |

Raw:`results/wk-open-image-20261018T032107Z/batches/NNNN/per-function.jsonl.gz`;same published first stops,0 compiler/0 KVM calls. Compiled load includes unchecked open/argument failures;it is not a claim that every original body was verified.
