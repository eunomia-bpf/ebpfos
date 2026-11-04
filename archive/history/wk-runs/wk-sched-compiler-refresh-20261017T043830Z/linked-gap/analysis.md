# Compiled scheduler functions without a current link receipt

**551 compiled but unlinked:347 named verifier refusals,88 bodies not checked,116 own-body admitted with no current coherent link receipt.** The last group is runtime/entry work owned by RT; this census does not establish a link refusal for every member. The current linked cohort has263 scheduler functions. No new linking is claimed by joining tables.

The [completed827-root census](../analysis.md) supplies814 compiled/346 named own admissions/82 closures on compiler01061f9f and imageaa83. [RT's coherent2140-member switch](../../../../../experiments/rt-live/image-intake-analysis.md) supplies263 scheduler link receipts. Entry recipes and compiler/image inputs are not one controlled experiment; a current census refusal does not invalidate a separately checked RT entry recipe.

| Normalized cause | Functions | Owner |
|---|---:|---|
| runtime: own-body admitted; current coherent link receipt absent | 116 | RT |
| btf_prototype: native argument pointee must be scalar or a scalar-only struct | 89 | P / V |
| btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 57 | P / V |
| ownership: # must be referenced or trusted | 35 | U / V |
| pointer_provenance: # invalid mem access 'scalar' | 25 | U / V |
| other: # is ptr_<type> invalid variable offset: off=#, var_off=(#; #) | 20 | U / V |
| btf_metadata: pointer store: stored value is not a BTF pointer | 17 | U / V |
| other: # is ptr_<type> invalid negative access: off=-# | 16 | U / V |
| other: pointer store: destination is not writable | 16 | U / V |
| btf_prototype: arg## fixed memory cannot erase typed write authority | 15 | U / V |
| dependency not compiled | 6 | P / U / V / SC |
| inline assembly | 0 | P |
| unimplemented opcode | 0 | U |

[Every normalized class](classes.csv) ranks cause alone, with verdict scope only as a breakdown; [all551 names/PCs/owners](functions.csv), [counts](counts.csv). Four compiled roots in the complete census stop on missing internal compiled dependencies before their own bodies can be checked; the full [binding worklist](../call-binding-blockers.csv) and [uncompiled-callee ranking](../sched-uncompiled-callees-01.csv) retain actual names and overlapping reach. Missing real callees are never replaced by placeholders.

First generic-rule priorities: P/V native argument pointee ABI; V unknown reference type/entry prototype; U/V trusted-object transport, typed stores and bounded BTF offsets. SC owns actual source ABI/static/indirect binding where named in the full table. Admission adds no entry-execution or per-call-cost credit.

Raw source: `results/wk-sched-compiler-refresh-20261017T043830Z/sched/`;812 independently matched real KVM triplets. This is a host join of pushed results,0 new compiler calls/KVM loads. Older raw scoped runs were retired after their analyses and extracts were pushed; the current compressed scheduler receipt/source handoff remains.

[Uncompiled internal callees ranked within these551 functions](uncompiled-callees.csv): `wake_q_add` 526, `housekeeping_setup` 2, `do_idle` 2, `sysrq_sched_debug_show` 1, `sched_clock_init_late` 1. Counts are overlapping closure reach, not predicted admissions from one fix.
