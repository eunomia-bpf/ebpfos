**7,872 completed;4,603 compiled.** [All phase classes/owners](frontier-phases.csv).

| Phase | Leading first stop | Functions | Owner |
|---|---|---:|---|
| compile | native-boundary: outside original function lacks a checked native binding | 1,687 | P |
| compile | native-boundary: source ABI differs from matching-image FUNC_PROTO | 1,022 | P |
| compile | kernel-globals: LLVM ERROR: live Linux allocation lacks real kernel storage | 390 | U |
| compile | codegen: unsupported argument ABI | 39 | V |
| compile | assembly: opcode=POP64r; memory instruction requires its lowering: POP64r | 21 | P |
| compile | assembly: pointer exchange requires source alignment and typed pointer storage | 14 | V |
| compiled load | btf_prototype: native argument pointee must be scalar or a scalar-only struct | 422 | V |
| compiled load | ownership: # must be referenced or trusted | 346 | U |
| compiled load | btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 154 | V |
| compiled load | other: pointer store: destination is not writable | 115 | V |
| compiled load | other: # type=scalar expected=fp | 94 | V |
| compiled load | unresolved_symbol: unresolved extern or call binding | 94 | P |

Raw:`results/wk-open-image-20261019T033119Z/batches/NNNN/per-function.jsonl.gz`;same published first stops,0 compiler/0 KVM calls. Compiled load includes unchecked open/argument failures;it is not a claim that every original body was verified.
