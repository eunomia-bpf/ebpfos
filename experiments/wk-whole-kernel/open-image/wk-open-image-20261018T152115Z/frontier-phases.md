**20,224 completed;10,822 compiled.** [All phase classes/owners](frontier-phases.csv).

| Phase | Leading first stop | Functions | Owner |
|---|---|---:|---|
| compile | native-boundary: outside original function lacks a checked native binding | 5,334 | P |
| compile | native-boundary: source ABI differs from matching-image FUNC_PROTO | 2,135 | P |
| compile | kernel-globals: LLVM ERROR: live Linux allocation lacks real kernel storage | 1,529 | U |
| compile | codegen: unsupported argument ABI | 183 | V |
| compile | types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 54 | SC |
| compile | assembly: pointer exchange requires source alignment and typed pointer storage | 35 | V |
| compiled load | btf_prototype: native argument pointee must be scalar or a scalar-only struct | 1,075 | V |
| compiled load | ownership: # must be referenced or trusted | 898 | U |
| compiled load | btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 428 | V |
| compiled load | pointer_provenance: # invalid mem access 'scalar' | 374 | V |
| compiled load | btf_prototype: Caller passes invalid args into func## ('<symbol>') | 276 | V |
| compiled load | other: pointer store: destination is not writable | 249 | V |

Raw:`results/wk-open-image-20261018T152115Z/batches/NNNN/per-function.jsonl.gz`;same published first stops,0 compiler/0 KVM calls. Compiled load includes unchecked open/argument failures;it is not a claim that every original body was verified.
