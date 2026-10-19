**1,280 completed;863 compiled.** [All phase classes/owners](frontier-phases.csv).

| Phase | Leading first stop | Functions | Owner |
|---|---|---:|---|
| compile | native-boundary: outside original function lacks a checked native binding | 223 | P |
| compile | native-boundary: source ABI differs from matching-image FUNC_PROTO | 129 | P |
| compile | kernel-globals: LLVM ERROR: live Linux allocation lacks real kernel storage | 50 | U |
| compile | types: checked NULL use: undefined pointer requires a defined source operand | 7 | V |
| compile | assembly: pointer exchange requires source alignment and typed pointer storage | 4 | V |
| compile | assembly: opcode=RDPMC; effect instruction requires its lowering: RDPMC | 2 | P |
| compiled load | btf_prototype: native argument pointee must be scalar or a scalar-only struct | 98 | V |
| compiled load | ownership: # must be referenced or trusted | 41 | U |
| compiled load | other: # type=scalar expected=fp | 23 | V |
| compiled load | btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 22 | V |
| compiled load | other: pointer store: destination is not writable | 22 | V |
| compiled load | other: # is ptr_<type> invalid variable offset: off=#, var_off=(#; #) | 15 | V |

Raw:`results/wk-open-image-20261019T194106Z/batches/NNNN/per-function.jsonl.gz`;same published first stops,0 compiler/0 KVM calls. Compiled load includes unchecked open/argument failures;it is not a claim that every original body was verified.
