**2,880 completed;1,606 compiled.** [All phase classes/owners](frontier-phases.csv).

| Phase | Leading first stop | Functions | Owner |
|---|---|---:|---|
| compile | native-boundary: outside original function lacks a checked native binding | 581 | P |
| compile | native-boundary: source ABI differs from matching-image FUNC_PROTO | 446 | P |
| compile | kernel-globals: LLVM ERROR: live Linux allocation lacks real kernel storage | 167 | U |
| compile | assembly: opcode=POP64r; memory instruction requires its lowering: POP64r | 19 | P |
| compile | assembly: typed CPU/context storage binding required | 5 | U |
| compile | assembly: opcode=MOV64rd; effect instruction requires its lowering: MOV64rd | 4 | P |
| compiled load | btf_prototype: native argument pointee must be scalar or a scalar-only struct | 162 | V |
| compiled load | ownership: # must be referenced or trusted | 54 | U |
| compiled load | btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 38 | V |
| compiled load | unresolved_symbol: unresolved extern or call binding | 35 | P |
| compiled load | other: # type=scalar expected=fp | 28 | V |
| compiled load | other: # is ptr_<type> invalid variable offset: off=#, var_off=(#; #) | 24 | V |

Raw:`results/wk-open-image-20261019T033119Z/batches/NNNN/per-function.jsonl.gz`;same published first stops,0 compiler/0 KVM calls. Compiled load includes unchecked open/argument failures;it is not a claim that every original body was verified.
