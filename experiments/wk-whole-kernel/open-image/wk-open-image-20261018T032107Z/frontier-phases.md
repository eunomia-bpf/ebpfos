**10,432 completed;5,745 compiled.** [All phase classes/owners](frontier-phases.csv).

| Phase | Leading first stop | Functions | Owner |
|---|---|---:|---|
| compile | native-boundary: outside original function lacks a checked native binding | 2,649 | P |
| compile | native-boundary: source ABI differs from matching-image FUNC_PROTO | 1,120 | P |
| compile | kernel-globals: LLVM ERROR: live Linux allocation lacks real kernel storage | 721 | U |
| compile | codegen: unsupported argument ABI | 89 | V |
| compile | assembly: pointer exchange requires source alignment and typed pointer storage | 25 | V |
| compile | types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 22 | SC |
| compiled load | btf_prototype: native argument pointee must be scalar or a scalar-only struct | 518 | V |
| compiled load | ownership: # must be referenced or trusted | 385 | U |
| compiled load | btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 197 | V |
| compiled load | pointer_provenance: # invalid mem access 'scalar' | 186 | V |
| compiled load | other: # is ptr_<type> invalid variable offset: off=#, var_off=(#; #) | 125 | V |
| compiled load | other: pointer store: destination is not writable | 121 | V |

Raw:`results/wk-open-image-20261018T032107Z/batches/NNNN/per-function.jsonl.gz`;same published first stops,0 compiler/0 KVM calls. Compiled load includes unchecked open/argument failures;it is not a claim that every original body was verified.
