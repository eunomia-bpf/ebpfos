**14,464 completed;8,286 compiled.** [All phase classes/owners](frontier-phases.csv).

| Phase | Leading first stop | Functions | Owner |
|---|---|---:|---|
| compile | native-boundary: outside original function lacks a checked native binding | 3,576 | P |
| compile | native-boundary: source ABI differs from matching-image FUNC_PROTO | 1,419 | P |
| compile | kernel-globals: LLVM ERROR: live Linux allocation lacks real kernel storage | 916 | U |
| compile | codegen: unsupported argument ABI | 121 | V |
| compile | types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 33 | SC |
| compile | assembly: pointer exchange requires source alignment and typed pointer storage | 30 | V |
| compiled load | btf_prototype: native argument pointee must be scalar or a scalar-only struct | 912 | V |
| compiled load | ownership: # must be referenced or trusted | 660 | U |
| compiled load | btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 318 | V |
| compiled load | pointer_provenance: # invalid mem access 'scalar' | 292 | V |
| compiled load | other: pointer store: destination is not writable | 190 | V |
| compiled load | other: # type=scalar expected=fp | 174 | V |

Raw:`results/wk-open-image-20261018T032107Z/batches/NNNN/per-function.jsonl.gz`;same published first stops,0 compiler/0 KVM calls. Compiled load includes unchecked open/argument failures;it is not a claim that every original body was verified.
