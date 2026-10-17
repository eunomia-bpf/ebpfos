# Named verifier stops among compiled but unlinked scheduler originals

The coherent latest join has564 compiled-but-unlinked originals:355 named rejections,94 unchecked bodies and115 own-admitted bodies with separate runtime obligations. This table ranks **only actual named verifier rejections** by normalized cause alone;kind sets are a breakdown. [Every class and owner](verifier-stops.csv),[all564 functions with instruction/provider and raw-evidence citations](functions.csv),[complete mixed verifier/preparation/link frontier](classes.csv). No new compiler,KVM or linking call is made by this aggregation.

| Normalized named stop | Functions | Owners |
|---|---:|---|
| btf_prototype: native argument pointee must be scalar or a scalar-only struct | 77 | P / V |
| ownership: # must be referenced or trusted | 31 | U / V |
| pointer_provenance: # invalid mem access 'scalar' | 22 | U / V |
| memory_write_authority: write into map forbidden, value_size=# off=# size=# | 20 | U / V |
| other: pointer store: destination is not writable | 16 | U / V |
| other: # type=untrusted_ptr_ expected=ptr_, trusted_ptr_, rcu_ptr_ | 15 | U / V |
| memory_bounds: access beyond BTF type bounds | 12 | U / V |
| btf_prototype: arg## fixed memory cannot erase typed write authority | 11 | U / V |
| global_linkage: callback function not static | 9 | U / V |
| btf_metadata: pointer store: stored value is not a BTF pointer | 8 | U / V |

The67 reference-extent frontier members comprise **4 named rejections/63 unchecked bodies**,not67 named verifier rejections. Entry contracts42 are already own-admitted and belong to linking. Trust32 comprises31 named rejections/1 own-admitted runtime obligation. The26 typed-write contract members comprise11 named rejects/10 unchecked/5 runtime obligations. Six dependency-not-compiled bodies have no named verdict;the callee rank remains separate. Assembly/opcode/dependency zero rows are explicit in the named-stop extract and nonzero compile/preparation rows remain visible in the complete frontier.

All77 pointee rejections split8 scheduler logic/69 instrumentation,with0 trace-forwarding wrappers. Trust31 is scheduler logic. Independent runtime evidence remains249/827 scheduler and352 whole-image linked;new image8fea per-function entry hits and per-call costs remain unmeasured. The primary census remains813/323/81 on aeda;the current827-only compiler refresh is pending.
