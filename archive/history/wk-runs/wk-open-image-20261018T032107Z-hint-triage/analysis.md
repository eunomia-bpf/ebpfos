# What hints can and cannot fix in the open-boundary census

Through published batch **327**: **20,965/20,965 completed;11,187 compiled;4,573 own-body admitted;6,614 compiled without own-body admission**. Every such original is in the numbered [per-function CSVs](functions-01.csv),with exact saved stop,own/load PC,subprogram,stage,classification reason and owning workstream. [Snapshot](snapshot.csv),[all updates](rounds.csv). Compiler`e98bb0237fc343adeb66ee1a3af148ac85b7f790`;image/configuration/limits are those of the unchanged active census. No compiler or KVM is run by this report.

| Group | Current first stops | Only this group observed* | Also another group in historical checks* | Owners |
|---|---:|---:|---:|---|
| hint-able | 2,871 | 2,868 | 3 | U:2094;V:777 |
| not hint-able | 3,337 | 3,332 | 5 | P:1671;P/V:223;P/WK:157;SC:29;U:728;V:330;WK/V:199 |
| unknown | 406 | 405 | 1 | U:55;V:351 |

*“Only observed” is a statement about saved evidence,not proof that this is the function's sole remaining blocker. All functions stop at a first failing obligation;unvisited instructions and unexamined bodies remain censored. Proven exclusive-blocker counts are **unmeasured for all three groups**,not zero. Historical checks use separate compiler/image/entry recipes;they identify observed masking and mixed obligations,not a causal change in the current program. The longitudinal supplement is limited to committed`experiments/proto/archive/typed-memory/*/changed-bodies.csv`tables;it is not an exhaustive search of all past experiments. Every current unverified census function is classified regardless of historical coverage. [Group counts](groups.csv),[workstream totals](workstreams.csv),[historical changed-stop chains](historical-stop-chains-01.csv),[counted transitions](masking-summary.csv). This selected historical population cannot supply an unbiased success-rate multiplier. [Semantic normalization readback](../wk-open-image-hint-triage-20261017/semantic-normalization-readback.csv) checks the same4676 batch221 originals:316 labels and0 owners change after removing incidental symbol/type-driven lock categories,with0 group or verdict changes. [Every correction](../wk-open-image-hint-triage-20261017/semantic-normalization.csv);the earlier source/tables remain compressed.

[Actual argument/caller triage](producer-triage.csv) inspects963 saved STRUCT-pointee, generic caller or possibly-NULL stops. 293 receive a proved actual frame pointer at a native call and move unknown→not hint-able(P):local pointer-bearing record transport needs ABI/code shape work. 157 have an executed immediate-zero argument at the failing native call and move hint-able→not hint-able(P/WK):a non-NULL hint would be false;repair the checked boundary composition. Generic caller refusals additionally retain their immediately preceding executed-call explanation. Address-space/object representation and argument ABI failures stay separate from conditional range/permission facts;ambiguous type candidates remain unknown. No load-driver PC becomes an own-body PC. `expected=fp` means frame pointer(P/V),while `expected pointer to func` remains callback linkage(SC). This changes0 compilation,verdict,PC or link flags. Topological listings,prototype preambles and stale argument states supply no evidence. [Earlier same-batch readback](../wk-open-image-hint-triage-20261017/producer-triage-readback.csv) retains the initial99 corrections;the [caller/frame readback](../wk-entry-contract-triage-20261018/analysis.md) records the next complete saved-log analysis.

## hint-able: top ten normalized stops

| Cause | Functions | Owner | Own rejected /not checked |
|---|---:|---|---|
| ownership: # must be referenced or trusted | 936 | U | 936/0 |
| pointer_provenance: # invalid mem access 'scalar' | 385 | U | 385/0 |
| other: pointer store: destination is not writable | 257 | U | 257/0 |
| memory_bounds: invalid access to memory, mem_size=# off=# size=# | 187 | V | 187/0 |
| offset_bounds: math between percpu_untrusted_ptr_ pointer and register with unbounded min value is not al | 154 | V | 154/0 |
| btf_metadata: pointer store: stored value is not a BTF pointer | 131 | U | 131/0 |
| other: # cannot write into rdonly_untrusted_mem | 131 | U | 131/0 |
| memory_write_authority: write into map forbidden, value_size=# off=# size=# | 104 | U | 104/0 |
| field_authority: pointer store: field authority missing for func## type=# off=# size=# | 100 | U | 100/0 |
| memory_bounds: invalid access to map value, value_size=# off=# size=# | 86 | V | 0/86 |

## not hint-able: top ten normalized stops

| Cause | Functions | Owner | Own rejected /not checked |
|---|---:|---|---|
| btf_prototype: native argument pointee must be scalar or a scalar-only struct [pointee UNKNOWN] | 562 | P | 562/0 |
| btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# [pointee UNKNOWN] | 390 | P | 0/390 |
| btf_prototype: native argument pointee must be scalar or a scalar-only struct [pointee STRUCT] | 293 | P | 293/0 |
| other: # type=scalar expected=fp | 223 | P/V | 181/42 |
| typed_pointer_offset: # is ptr_<type> invalid variable offset: off=#, var_off=(#; #) | 199 | U | 199/0 |
| caller_contract: BTF object/offset requirement not met | 191 | WK/V | 0/191 |
| pointer_provenance: Possibly NULL pointer passed to trusted arg# | 157 | P/WK | 157/0 |
| memory_bounds: access beyond BTF type bounds | 151 | U | 151/0 |
| unresolved_symbol: unresolved extern or call binding | 128 | P | 0/128 |
| other: # type=map_value expected=ptr_, trusted_ptr_, rcu_ptr_ | 107 | V | 0/107 |

## unknown: top ten normalized stops

| Cause | Functions | Owner | Own rejected /not checked |
|---|---:|---|---|
| btf_prototype: native argument pointee must be scalar or a scalar-only struct [pointee STRUCT] | 187 | V | 187/0 |
| caller_contract: ambiguous BTF type candidates | 48 | V | 0/48 |
| other: pointer store: stored value is untrusted or expired | 38 | U | 38/0 |
| native_argument: kernel function <symbol> args## expected pointer to STRUCT raw_spinlock but # has a pointe | 27 | V | 27/0 |
| other: # is not a scalar | 22 | V | 10/12 |
| btf_metadata: pointer store: incompatible BTF pointee | 17 | U | 17/0 |
| other: # type=rdonly_percpu_untrusted_mem expected=percpu_ptr_, percpu_rcu_ptr_, percpu_trusted_p | 13 | V | 13/0 |
| caller_contract: BTF type candidate matching failure | 11 | V | 0/11 |
| btf_prototype: native argument pointee must be scalar or a scalar-only struct [pointee UNION] | 9 | V | 9/0 |
| pointer_provenance: # #-bit pointer arithmetic prohibited | 8 | V | 8/0 |

## Ceiling and what remains unknown

**Hint ceiling: at most2,871 additional own-body admissions among the classified hint-able frontier**,or at most7,444/11,187 own admissions including those already admitted,conditional on every required fact being valid,proved and transported,and no later non-hint-able stop. This is an optimistic conditional ceiling,not an expected gain. It would be incorrect to say all2,871 would verify. The data provides no positive guaranteed gain:the defensible range is0..2,871. If every unknown also turns out hint-able,the looser additional ceiling is3,277. [Ceiling scenarios](ceiling.csv).

This accounts for sequential masking by leaving downstream outcomes unknown rather than summing past hint gains or declaring exclusive blockers. The saved paired experiments show real NULL→callback ABI,range/code shape→write-authority,andNULL→untrusted/expired transitions,including advances with zero admissions. The “only observed” column is useful for prioritization but is not substituted for the upper bound;old non-hint-able stops may already be fixed in today's different recipe. The remaining experiment is matched staged discharge of actual proved facts and re-verification of each newly exposed stop,without weakening checks or changing budgets.

Hint-able means the *check asks for a fact*:valid non-NULL phase,bounds/extent/alignment,live trusted typed value,or legitimate write ownership. It does not mean the fact is true or that an unchecked annotation is allowed. All initialization,writers,aliases,publication,bulk effects and lifetime must justify it;intentional NULL,expired values and genuinely read-only storage still refuse. Symbolic/negative BTF offsets,partial pointer-member operations,opaque/prototype/callback ABIs and missing native bindings require representation,dispatch,contract or code-shape work and are not counted as mere bounds/type hints. A STRUCT scalar-pointee error remains unknown until its actual producer distinguishes typed incoming objects from stack/transport obligations. Untrusted-or-expired and incompatible-pointee stops likewise retain triage.

There are also **79 own-admitted originals whose complete load refuses elsewhere**,retained separately in [own-admitted/load-refused CSVs](own-admitted-load-refused-01.csv). They are not relabeled as failed own bodies or dropped from the full-load accounting. The headline denominator is compiled minus own-body admitted;complete-load and all-eBPF closure remain separate. Neither this ceiling nor native-set satisfaction establishes a replaceable closure or a new linked function.

Raw source:`results/wk-open-image-20261018T032107Z/batches/NNNN/per-function.jsonl.gz`,with the published named-body audits and saved KVM triplets. Compressed projections are under`results/wk-open-image-20261018T032107Z/hint-triage/`;canonical IR/BTF/images are neither copied nor modified. Numbered data CSVs remain≤1MB. The watcher includes each newly published batch and publishes explicit paths;this is receipt analysis,not another coverage epoch. The [initial independent data readback](../wk-open-image-hint-triage-20261017/initial-readback.csv) checks all4,635 originals through batch220 against their exact saved stop and own PC;four host test methods protect opaque ABI versus hint facts,normalization,unchecked-body PCs,relative paths and the separate full-load-only cohort. Raw host controls/readback remain under`hint-triage/`. The first CLI reader stopped before publication on relative-versus-absolute path spelling;`hint-triage-initial-path-error.txt.gz` retains that host refusal. Normalizing the reader input changes0 verdicts.
