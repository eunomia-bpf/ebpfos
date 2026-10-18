**9,920 completed;5,562 compiled.** [All phase classes/owners](frontier-phases.csv).

| Phase | Leading first stop | Functions | Owner |
|---|---|---:|---|
| compile | native-boundary: outside original function lacks a checked native binding | 2,533 | P |
| compile | native-boundary: source ABI differs from matching-image FUNC_PROTO | 1,114 | P |
| compile | kernel-globals: LLVM ERROR: live Linux allocation lacks real kernel storage | 537 | U |
| compile | codegen: unsupported argument ABI | 75 | V |
| compile | assembly: pointer exchange requires source alignment and typed pointer storage | 25 | V |
| compile | types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 18 | SC |
| compiled load | btf_prototype: native argument pointee must be scalar or a scalar-only struct | 511 | V |
| compiled load | ownership: # must be referenced or trusted | 377 | U |
| compiled load | btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 191 | V |
| compiled load | pointer_provenance: # invalid mem access 'scalar' | 179 | V |
| compiled load | other: # is ptr_<type> invalid variable offset: off=#, var_off=(#; #) | 124 | V |
| compiled load | other: pointer store: destination is not writable | 118 | V |

Raw:`results/wk-open-image-20261018T032107Z/batches/NNNN/per-function.jsonl.gz`;same published first stops,0 compiler/0 KVM calls. Compiled load includes unchecked open/argument failures;it is not a claim that every original body was verified.
