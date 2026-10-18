**3,328 completed;1,862 compiled.** [All phase classes/owners](frontier-phases.csv).

| Phase | Leading first stop | Functions | Owner |
|---|---|---:|---|
| compile | native-boundary: outside original function lacks a checked native binding | 648 | P |
| compile | native-boundary: source ABI differs from matching-image FUNC_PROTO | 532 | P |
| compile | kernel-globals: LLVM ERROR: live Linux allocation lacks real kernel storage | 239 | U |
| compile | assembly: opcode=POP64r; memory instruction requires its lowering: POP64r | 12 | P |
| compile | codegen: unsupported argument ABI | 6 | V |
| compile | assembly: pointer exchange requires source alignment and typed pointer storage | 4 | V |
| compiled load | btf_prototype: native argument pointee must be scalar or a scalar-only struct | 176 | V |
| compiled load | ownership: # must be referenced or trusted | 71 | U |
| compiled load | unresolved_symbol: unresolved extern or call binding | 48 | P |
| compiled load | other: # is ptr_<type> invalid variable offset: off=#, var_off=(#; #) | 46 | V |
| compiled load | btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 41 | V |
| compiled load | other: # type=scalar expected=fp | 27 | V |

Raw:`results/wk-open-image-20261018T032107Z/batches/NNNN/per-function.jsonl.gz`;same published first stops,0 compiler/0 KVM calls. Compiled load includes unchecked open/argument failures;it is not a claim that every original body was verified.
