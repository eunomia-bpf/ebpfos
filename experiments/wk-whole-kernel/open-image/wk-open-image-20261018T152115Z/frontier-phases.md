**18,560 completed;10,061 compiled.** [All phase classes/owners](frontier-phases.csv).

| Phase | Leading first stop | Functions | Owner |
|---|---|---:|---|
| compile | native-boundary: outside original function lacks a checked native binding | 4,820 | P |
| compile | native-boundary: source ABI differs from matching-image FUNC_PROTO | 1,798 | P |
| compile | kernel-globals: LLVM ERROR: live Linux allocation lacks real kernel storage | 1,491 | U |
| compile | codegen: unsupported argument ABI | 171 | V |
| compile | types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 52 | SC |
| compile | assembly: pointer exchange requires source alignment and typed pointer storage | 35 | V |
| compiled load | btf_prototype: native argument pointee must be scalar or a scalar-only struct | 1,031 | V |
| compiled load | ownership: # must be referenced or trusted | 813 | U |
| compiled load | btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 403 | V |
| compiled load | pointer_provenance: # invalid mem access 'scalar' | 361 | V |
| compiled load | btf_prototype: Caller passes invalid args into func## ('<symbol>') | 224 | V |
| compiled load | other: pointer store: destination is not writable | 220 | V |

Raw:`results/wk-open-image-20261018T152115Z/batches/NNNN/per-function.jsonl.gz`;same published first stops,0 compiler/0 KVM calls. Compiled load includes unchecked open/argument failures;it is not a claim that every original body was verified.
