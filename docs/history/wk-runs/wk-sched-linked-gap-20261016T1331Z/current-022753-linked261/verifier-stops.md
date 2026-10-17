# Scheduler stops after the364-function runtime switch

**553 compiled but unlinked:351 named rejects /92 unchecked /110 own-admitted runtime obligations.** The814/310/82 source census remains frozen;later compiled entry graphs use a separate recipe.

| Normalized named verifier stop | Functions | Owners |
|---|---:|---|
| `btf_prototype: native argument pointee must be scalar or a scalar-only struct` | 77 | P / V |
| `offset_bounds: math between percpu_ptr_ pointer and register with unbounded min value is not allowed` | 65 | U / V |
| `pointer_provenance: # invalid mem access 'scalar'` | 22 | U / V |
| `ownership: # must be referenced or trusted` | 18 | U / V |
| `memory_write_authority: write into map forbidden, value_size=# off=# size=#` | 17 | U / V |
| `other: # is ptr_<type> invalid variable offset: off=#, var_off=(#; #)` | 17 | U / V |
| `other: # is ptr_<type> invalid negative access: off=-#` | 15 | U / V |
| `other: pointer store: destination is not writable` | 12 | U / V |
| `memory_bounds: access beyond BTF type bounds` | 10 | U / V |
| `btf_metadata: pointer store: stored value is not a BTF pointer` | 8 | U / V |
| `other: # type=scalar expected=fp` | 8 | U / V |
| `pointer_provenance: Possibly NULL pointer passed to trusted arg2` | 8 | V |
| `inline assembly` | 0 | P |
| `unimplemented opcode` | 0 | U |
| `dependency not compiled` | 0 | P / U / V / SC |

[Every class](classes.csv),[every function and actual PC](functions.csv),[uncompiled callees ranked by roots blocked](internal-blocking-callees.csv). The zero dependency row above refers to named own-body rejections;the full frontier retains six unchecked dependency stops. Missing compiled bodies never receive placeholders.
