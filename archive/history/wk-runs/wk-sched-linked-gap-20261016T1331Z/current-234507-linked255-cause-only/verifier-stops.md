# Named verifier stops ranked by cause, with BTF types as breakdown

The current558-name set still partitions353 named rejects,94 unchecked bodies and111 own-admitted runtime obligations. Every verdict,PC,failed subprogram andowner isunchanged. The variable-offset check isnowone23-member named class,notnine classes keyed byrecord spelling. Negative BTF access isone15-member frontier class(14 named/1 runtime),not six.

| Normalized named verifier stop | Functions | Owners |
|---|---:|---|
| `btf_prototype: native argument pointee must be scalar or a scalar-only struct` | 77 | P / V |
| `ownership: # must be referenced or trusted` | 31 | U / V |
| `other: # is ptr_<type> invalid variable offset: off=#, var_off=(#; #)` | 23 | U / V |
| `pointer_provenance: # invalid mem access 'scalar'` | 22 | U / V |
| `memory_write_authority: write into map forbidden, value_size=# off=# size=#` | 18 | U / V |
| `other: pointer store: destination is not writable` | 16 | U / V |
| `other: # type=untrusted_ptr_ expected=ptr_, trusted_ptr_, rcu_ptr_` | 15 | U / V |
| `other: # is ptr_<type> invalid negative access: off=-#` | 14 | U / V |
| `memory_bounds: access beyond BTF type bounds` | 12 | U / V |
| `btf_prototype: arg## fixed memory cannot erase typed write authority` | 11 | U / V |
| `global_linkage: callback function not static` | 9 | U / V |
| `btf_metadata: pointer store: stored value is not a BTF pointer` | 8 | U / V |

[All named classes](verifier-stops.csv),[complete cause-first frontier](classes.csv),[every function andoriginal cause](functions.csv),[type breakdown](pointee-breakdown.csv),[changed labels](changed-labels.csv). Assembly/opcode/dependency zero rows remain explicit for named stops;the full frontier retains6 dependency-not-compiled bodies without named verdicts. Uncompiled callee reach isunchanged:[530 roots reach wake_q_add](../current-234507-linked255/internal-blocking-callees.csv). Real compiled global providers remain mandatory;no placeholder isintroduced. No new compiler,KVM,admission orlink credit.
