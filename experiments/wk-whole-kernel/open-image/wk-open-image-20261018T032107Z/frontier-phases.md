**8,832 completed;5,122 compiled.** [All phase classes/owners](frontier-phases.csv).

| Phase | Leading first stop | Functions | Owner |
|---|---|---:|---|
| compile | native-boundary: outside original function lacks a checked native binding | 1,995 | P |
| compile | native-boundary: source ABI differs from matching-image FUNC_PROTO | 1,081 | P |
| compile | kernel-globals: LLVM ERROR: live Linux allocation lacks real kernel storage | 501 | U |
| compile | codegen: unsupported argument ABI | 57 | V |
| compile | codegen: BPF stack limit exceeded | 14 | U |
| compile | assembly: opcode=POP64r; memory instruction requires its lowering: POP64r | 13 | P |
| compiled load | btf_prototype: native argument pointee must be scalar or a scalar-only struct | 489 | V |
| compiled load | ownership: # must be referenced or trusted | 365 | U |
| compiled load | btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 159 | V |
| compiled load | pointer_provenance: # invalid mem access 'scalar' | 143 | V |
| compiled load | other: pointer store: destination is not writable | 118 | V |
| compiled load | other: # is ptr_<type> invalid variable offset: off=#, var_off=(#; #) | 116 | V |

Raw:`results/wk-open-image-20261018T032107Z/batches/NNNN/per-function.jsonl.gz`;same published first stops,0 compiler/0 KVM calls. Compiled load includes unchecked open/argument failures;it is not a claim that every original body was verified.
