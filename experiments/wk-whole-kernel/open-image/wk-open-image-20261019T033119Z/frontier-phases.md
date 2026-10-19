**1,856 completed;1,184 compiled.** [All phase classes/owners](frontier-phases.csv).

| Phase | Leading first stop | Functions | Owner |
|---|---|---:|---|
| compile | native-boundary: outside original function lacks a checked native binding | 351 | P |
| compile | native-boundary: source ABI differs from matching-image FUNC_PROTO | 194 | P |
| compile | kernel-globals: LLVM ERROR: live Linux allocation lacks real kernel storage | 93 | U |
| compile | assembly: opcode=POP64r; memory instruction requires its lowering: POP64r | 5 | P |
| compile | assembly: opcode=MOV64rd; effect instruction requires its lowering: MOV64rd | 4 | P |
| compile | assembly: pointer exchange requires source alignment and typed pointer storage | 4 | V |
| compiled load | btf_prototype: native argument pointee must be scalar or a scalar-only struct | 142 | V |
| compiled load | ownership: # must be referenced or trusted | 46 | U |
| compiled load | btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 29 | V |
| compiled load | other: # type=scalar expected=fp | 26 | V |
| compiled load | other: pointer store: destination is not writable | 22 | V |
| compiled load | offset_bounds: math between percpu_untrusted_ptr_ pointer and register with unbounded min value is not al | 20 | V |

Raw:`results/wk-open-image-20261019T033119Z/batches/NNNN/per-function.jsonl.gz`;same published first stops,0 compiler/0 KVM calls. Compiled load includes unchecked open/argument failures;it is not a claim that every original body was verified.
