**7,744 completed;4,531 compiled.** [All phase classes/owners](frontier-phases.csv).

| Phase | Leading first stop | Functions | Owner |
|---|---|---:|---|
| compile | native-boundary: outside original function lacks a checked native binding | 1,644 | P |
| compile | native-boundary: source ABI differs from matching-image FUNC_PROTO | 1,011 | P |
| compile | kernel-globals: LLVM ERROR: live Linux allocation lacks real kernel storage | 389 | U |
| compile | codegen: unsupported argument ABI | 38 | V |
| compile | types: checked NULL use: undefined pointer requires a defined source operand | 31 | V |
| compile | assembly: opcode=POP64r; memory instruction requires its lowering: POP64r | 21 | P |
| compiled load | btf_prototype: native argument pointee must be scalar or a scalar-only struct | 412 | V |
| compiled load | ownership: # must be referenced or trusted | 329 | U |
| compiled load | btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 146 | V |
| compiled load | other: pointer store: destination is not writable | 115 | V |
| compiled load | unresolved_symbol: unresolved extern or call binding | 94 | P |
| compiled load | other: # type=scalar expected=fp | 92 | V |

Raw:`results/wk-open-image-20261019T194106Z/batches/NNNN/per-function.jsonl.gz`;same published first stops,0 compiler/0 KVM calls. Compiled load includes unchecked open/argument failures;it is not a claim that every original body was verified.
