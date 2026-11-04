# Verifier stops among the current 558 compiled but unlinked scheduler functions

**353 named verifier rejections; 94 bodies unchecked; 111 own-admitted bodies with runtime obligations.** Counts use the last complete primary census (813/323/81, aeda image) and RT’s independently measured 358-function cohort (255 scheduler, new aa83 image). This is a name join across disclosed recipes, not a causal compiler delta. The active 827-only run has 814 compiled; its new named verdicts and closure remain pending.

| Normalized named verifier stop | Functions | Owners |
|---|---:|---|
| btf_prototype: native argument pointee must be scalar or a scalar-only struct | 77 | P / V |
| ownership: # must be referenced or trusted | 31 | U / V |
| pointer_provenance: # invalid mem access 'scalar' | 22 | U / V |
| memory_write_authority: write into map forbidden, value_size=# off=# size=# | 18 | U / V |
| other: pointer store: destination is not writable | 16 | U / V |
| other: # type=untrusted_ptr_ expected=ptr_, trusted_ptr_, rcu_ptr_ | 15 | U / V |
| memory_bounds: access beyond BTF type bounds | 12 | U / V |
| btf_prototype: arg## fixed memory cannot erase typed write authority | 11 | U / V |
| global_linkage: callback function not static | 9 | U / V |
| btf_metadata: pointer store: stored value is not a BTF pointer | 8 | U / V |

[Every named class, owner and kind breakdown](verifier-stops.csv); [every remaining function, PC, failed subprogram and evidence](functions.csv); [all verifier/preparation/link classes](classes.csv). Classes rank by normalized cause alone. Assembly, unimplemented opcode and dependency-not-compiled have explicit zero rows in the named-stop extract. The complete frontier retains six dependency-not-compiled bodies, with no named verdict.

The 67 reference-extent members comprise 4 named rejects and 63 unchecked bodies; the 42 native-entry argument contracts are linking obligations. Trust has 31 named rejects plus one own-admitted runtime obligation. Pointee has 8 logic and 69 instrumentation rejections. Trace-forwarding wrappers add no named rejection in these leading classes. Two linked debug functions remove map-write rejects (20 to 18); four CPU-util arrivals remove compiled-call ABI obligations (5 to 1). These source-census stops remain valid on their original inputs; RT’s different graphs/imports now link the six functions.

The [internal callee rank](internal-blocking-callees.csv) and [all source blockers](blocking-callees.csv) are recomputed over exactly 558 remaining roots. Counts overlap and do not predict gains. Missing real compiled bodies remain dependency-not-compiled; no placeholder is substituted. This report adds zero compiler, KVM, link or timing calls.
