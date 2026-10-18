**20,544 completed;10,911 compiled.** [All phase classes/owners](frontier-phases.csv).

| Phase | Leading first stop | Functions | Owner |
|---|---|---:|---|
| compile | native-boundary: outside original function lacks a checked native binding | 5,385 | P |
| compile | native-boundary: source ABI differs from matching-image FUNC_PROTO | 2,276 | P |
| compile | kernel-globals: LLVM ERROR: live Linux allocation lacks real kernel storage | 1,586 | U |
| compile | codegen: unsupported argument ABI | 199 | V |
| compile | types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 54 | SC |
| compile | codegen: BPF stack limit exceeded | 33 | U |
| compiled load | btf_prototype: native argument pointee must be scalar or a scalar-only struct | 1,085 | V |
| compiled load | ownership: # must be referenced or trusted | 931 | U |
| compiled load | btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 432 | V |
| compiled load | pointer_provenance: # invalid mem access 'scalar' | 370 | V |
| compiled load | btf_prototype: Caller passes invalid args into func## ('<symbol>') | 282 | V |
| compiled load | other: pointer store: destination is not writable | 253 | V |

Raw:`results/wk-open-image-20261018T032107Z/batches/NNNN/per-function.jsonl.gz`;same published first stops,0 compiler/0 KVM calls. Compiled load includes unchecked open/argument failures;it is not a claim that every original body was verified.
