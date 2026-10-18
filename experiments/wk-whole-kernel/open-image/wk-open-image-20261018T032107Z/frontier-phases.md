**20,965 completed;11,187 compiled.** [All phase classes/owners](frontier-phases.csv).

| Phase | Leading first stop | Functions | Owner |
|---|---|---:|---|
| compile | native-boundary: outside original function lacks a checked native binding | 5,483 | P |
| compile | native-boundary: source ABI differs from matching-image FUNC_PROTO | 2,296 | P |
| compile | kernel-globals: LLVM ERROR: live Linux allocation lacks real kernel storage | 1,603 | U |
| compile | codegen: unsupported argument ABI | 201 | V |
| compile | types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 54 | SC |
| compile | codegen: BPF stack limit exceeded | 36 | U |
| compiled load | btf_prototype: native argument pointee must be scalar or a scalar-only struct | 1,110 | V |
| compiled load | ownership: # must be referenced or trusted | 936 | U |
| compiled load | btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 458 | V |
| compiled load | pointer_provenance: # invalid mem access 'scalar' | 385 | V |
| compiled load | btf_prototype: Caller passes invalid args into func## ('<symbol>') | 287 | V |
| compiled load | other: pointer store: destination is not writable | 257 | V |

Raw:`results/wk-open-image-20261018T032107Z/batches/NNNN/per-function.jsonl.gz`;same published first stops,0 compiler/0 KVM calls. Compiled load includes unchecked open/argument failures;it is not a claim that every original body was verified.
