**4,096 completed;2,336 compiled.** [All phase classes/owners](frontier-phases.csv).

| Phase | Leading first stop | Functions | Owner |
|---|---|---:|---|
| compile | native-boundary: outside original function lacks a checked native binding | 788 | P |
| compile | native-boundary: source ABI differs from matching-image FUNC_PROTO | 622 | P |
| compile | kernel-globals: LLVM ERROR: live Linux allocation lacks real kernel storage | 287 | U |
| compile | codegen: unsupported argument ABI | 18 | V |
| compile | assembly: opcode=POP64r; memory instruction requires its lowering: POP64r | 13 | P |
| compile | codegen: BPF stack limit exceeded | 5 | U |
| compiled load | btf_prototype: native argument pointee must be scalar or a scalar-only struct | 242 | V |
| compiled load | ownership: # must be referenced or trusted | 124 | U |
| compiled load | btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 61 | V |
| compiled load | other: # is ptr_<type> invalid variable offset: off=#, var_off=(#; #) | 56 | V |
| compiled load | unresolved_symbol: unresolved extern or call binding | 51 | P |
| compiled load | other: pointer store: destination is not writable | 44 | V |

Raw:`results/wk-open-image-20261018T032107Z/batches/NNNN/per-function.jsonl.gz`;same published first stops,0 compiler/0 KVM calls. Compiled load includes unchecked open/argument failures;it is not a claim that every original body was verified.
