**11,200 completed;6,191 compiled.** [All phase classes/owners](frontier-phases.csv).

| Phase | Leading first stop | Functions | Owner |
|---|---|---:|---|
| compile | native-boundary: outside original function lacks a checked native binding | 2,894 | P |
| compile | native-boundary: source ABI differs from matching-image FUNC_PROTO | 1,173 | P |
| compile | kernel-globals: LLVM ERROR: live Linux allocation lacks real kernel storage | 734 | U |
| compile | codegen: unsupported argument ABI | 93 | V |
| compile | assembly: pointer exchange requires source alignment and typed pointer storage | 27 | V |
| compile | types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 23 | SC |
| compiled load | btf_prototype: native argument pointee must be scalar or a scalar-only struct | 593 | V |
| compiled load | ownership: # must be referenced or trusted | 424 | U |
| compiled load | btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 217 | V |
| compiled load | pointer_provenance: # invalid mem access 'scalar' | 206 | V |
| compiled load | other: pointer store: destination is not writable | 134 | V |
| compiled load | other: # is ptr_<type> invalid variable offset: off=#, var_off=(#; #) | 130 | V |

Raw:`results/wk-open-image-20261018T032107Z/batches/NNNN/per-function.jsonl.gz`;same published first stops,0 compiler/0 KVM calls. Compiled load includes unchecked open/argument failures;it is not a claim that every original body was verified.
