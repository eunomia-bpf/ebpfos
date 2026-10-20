**11,392 completed;6,304 compiled.** [All phase classes/owners](frontier-phases.csv).

| Phase | Leading first stop | Functions | Owner |
|---|---|---:|---|
| compile | native-boundary: outside original function lacks a checked native binding | 2,919 | P |
| compile | native-boundary: source ABI differs from matching-image FUNC_PROTO | 1,187 | P |
| compile | kernel-globals: LLVM ERROR: live Linux allocation lacks real kernel storage | 689 | U |
| compile | codegen: unsupported argument ABI | 92 | V |
| compile | types: checked NULL use: undefined pointer requires a defined source operand | 47 | V |
| compile | assembly: pointer exchange requires source alignment and typed pointer storage | 30 | V |
| compiled load | btf_prototype: native argument pointee must be scalar or a scalar-only struct | 631 | V |
| compiled load | ownership: # must be referenced or trusted | 423 | U |
| compiled load | btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 223 | V |
| compiled load | pointer_provenance: # invalid mem access 'scalar' | 194 | V |
| compiled load | other: pointer store: destination is not writable | 137 | V |
| compiled load | other: # type=scalar expected=fp | 126 | V |

Raw:`results/wk-open-image-20261019T194106Z/batches/NNNN/per-function.jsonl.gz`;same published first stops,0 compiler/0 KVM calls. Compiled load includes unchecked open/argument failures;it is not a claim that every original body was verified.
