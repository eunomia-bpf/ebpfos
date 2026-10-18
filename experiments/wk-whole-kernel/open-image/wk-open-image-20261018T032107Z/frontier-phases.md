**13,120 completed;7,338 compiled.** [All phase classes/owners](frontier-phases.csv).

| Phase | Leading first stop | Functions | Owner |
|---|---|---:|---|
| compile | native-boundary: outside original function lacks a checked native binding | 3,312 | P |
| compile | native-boundary: source ABI differs from matching-image FUNC_PROTO | 1,362 | P |
| compile | kernel-globals: LLVM ERROR: live Linux allocation lacks real kernel storage | 868 | U |
| compile | codegen: unsupported argument ABI | 104 | V |
| compile | assembly: pointer exchange requires source alignment and typed pointer storage | 28 | V |
| compile | types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 25 | SC |
| compiled load | btf_prototype: native argument pointee must be scalar or a scalar-only struct | 778 | V |
| compiled load | ownership: # must be referenced or trusted | 520 | U |
| compiled load | btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 294 | V |
| compiled load | pointer_provenance: # invalid mem access 'scalar' | 255 | V |
| compiled load | other: pointer store: destination is not writable | 154 | V |
| compiled load | other: # type=scalar expected=fp | 146 | V |

Raw:`results/wk-open-image-20261018T032107Z/batches/NNNN/per-function.jsonl.gz`;same published first stops,0 compiler/0 KVM calls. Compiled load includes unchecked open/argument failures;it is not a claim that every original body was verified.
