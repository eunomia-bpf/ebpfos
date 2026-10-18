**12,864 completed;7,182 compiled.** [All phase classes/owners](frontier-phases.csv).

| Phase | Leading first stop | Functions | Owner |
|---|---|---:|---|
| compile | native-boundary: outside original function lacks a checked native binding | 3,243 | P |
| compile | native-boundary: source ABI differs from matching-image FUNC_PROTO | 1,345 | P |
| compile | kernel-globals: LLVM ERROR: live Linux allocation lacks real kernel storage | 859 | U |
| compile | codegen: unsupported argument ABI | 100 | V |
| compile | assembly: pointer exchange requires source alignment and typed pointer storage | 28 | V |
| compile | codegen: BPF stack limit exceeded | 24 | U |
| compiled load | btf_prototype: native argument pointee must be scalar or a scalar-only struct | 762 | V |
| compiled load | ownership: # must be referenced or trusted | 494 | U |
| compiled load | btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 289 | V |
| compiled load | pointer_provenance: # invalid mem access 'scalar' | 241 | V |
| compiled load | other: pointer store: destination is not writable | 148 | V |
| compiled load | other: # is ptr_<type> invalid variable offset: off=#, var_off=(#; #) | 144 | V |

Raw:`results/wk-open-image-20261018T032107Z/batches/NNNN/per-function.jsonl.gz`;same published first stops,0 compiler/0 KVM calls. Compiled load includes unchecked open/argument failures;it is not a claim that every original body was verified.
