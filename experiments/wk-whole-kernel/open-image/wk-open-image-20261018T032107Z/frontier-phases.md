**192 completed;170 compiled.** [All phase classes/owners](frontier-phases.csv).

| Phase | Leading first stop | Functions | Owner |
|---|---|---:|---|
| compile | native-boundary: source ABI differs from matching-image FUNC_PROTO | 22 | P |
| compiled load | btf_prototype: native argument pointee must be scalar or a scalar-only struct | 50 | V |
| compiled load | other: # type=scalar expected=fp | 16 | V |
| compiled load | btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 7 | V |
| compiled load | offset_bounds: math between percpu_untrusted_ptr_ pointer and register with unbounded min value is not al | 7 | V |
| compiled load | other: kernel function strlen args## pointer type INT char is not supported | 2 | V |
| compiled load | other: pointer store: stored value is untrusted or expired | 1 | V |

Raw:`results/wk-open-image-20261018T032107Z/batches/NNNN/per-function.jsonl.gz`;same published first stops,0 compiler/0 KVM calls. Compiled load includes unchecked open/argument failures;it is not a claim that every original body was verified.
